"""Core normalization logic with Claude API integration."""

from __future__ import annotations

import json
import logging
import os
from typing import TYPE_CHECKING

import anthropic

from .cache import NormalizationCache
from .canonical_terms import find_by_alias, get_canonical_names_formatted
from .models import Confidence, NormalizationResult
from .prompts import (
    DENORMALIZE_SYSTEM_PROMPT,
    DENORMALIZE_USER_PROMPT_TEMPLATE,
    NORMALIZE_SYSTEM_PROMPT,
    NORMALIZE_USER_PROMPT_TEMPLATE,
    get_site_conventions,
)

if TYPE_CHECKING:
    from .embeddings import EmbeddingMatcher

logger = logging.getLogger(__name__)


class NLUNormalizer:
    """Equipment name normalizer using Claude API and local caching."""

    def __init__(
        self,
        api_key: str | None = None,
        cache: NormalizationCache | None = None,
        model: str = "claude-sonnet-4-20250514",
        embedding_matcher: EmbeddingMatcher | None = None,
        enable_embeddings: bool = True,
    ) -> None:
        """Initialize the normalizer.

        Args:
            api_key: Anthropic API key. Defaults to ANTHROPIC_API_KEY env var.
            cache: Optional cache instance. Creates new DictCache if not provided.
            model: Claude model to use for API calls.
            embedding_matcher: Optional pre-loaded EmbeddingMatcher instance.
            enable_embeddings: Whether to use embedding matching (default True).
        """
        self._api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self._api_key:
            logger.warning("No API key provided - API calls will fail")
        self._client = anthropic.Anthropic(api_key=self._api_key) if self._api_key else None
        self._cache = cache or NormalizationCache()
        self._model = model
        self._embedding_matcher = embedding_matcher
        self._enable_embeddings = enable_embeddings

    @property
    def cache(self) -> NormalizationCache:
        """Access the cache instance."""
        return self._cache

    @property
    def embedding_matcher(self) -> EmbeddingMatcher | None:
        """Access the embedding matcher instance."""
        return self._embedding_matcher

    @property
    def embeddings_enabled(self) -> bool:
        """Check if embedding matching is enabled and available."""
        return self._enable_embeddings and self._embedding_matcher is not None

    @property
    def embeddings_device(self) -> str | None:
        """Get the device used for embeddings, or None if not available."""
        if self._embedding_matcher and self._embedding_matcher.is_loaded:
            return self._embedding_matcher.device
        return None

    def normalize(
        self,
        raw_terms: list[str],
        category: str | None = None,
        dry_run: bool = False,
    ) -> list[NormalizationResult]:
        """Normalize a batch of raw equipment terms to canonical forms.

        Args:
            raw_terms: List of raw equipment names to normalize.
            category: Optional category hint (inverter, module, battery).
            dry_run: If True, return local lookups only without API calls.

        Returns:
            List of NormalizationResult objects, one per input term.
        """
        results: list[NormalizationResult | None] = []
        terms_needing_lookup: list[tuple[int, str]] = []  # (index, term)

        # Phase 1: Check cache and local alias lookups
        for i, term in enumerate(raw_terms):
            # Check cache first
            cached = self._cache.get_normalized(term)
            if cached:
                results.append(cached)
                continue

            # Try local alias lookup
            local_match = find_by_alias(term)
            if local_match:
                result = NormalizationResult(
                    raw=term,
                    canonical=local_match["canonical"],
                    confidence=Confidence.HIGH,
                    cached=False,
                )
                results.append(result)
                self._cache.set_normalized(result)
                continue

            # Need further lookup
            terms_needing_lookup.append((i, term))
            results.append(None)  # Placeholder

        # Phase 2: Embedding matching for remaining terms
        terms_for_api: list[tuple[int, str]] = []
        if terms_needing_lookup and self.embeddings_enabled:
            lookup_terms = [term for _, term in terms_needing_lookup]
            embedding_matches = self._embedding_matcher.batch_find_matches(lookup_terms)

            for (orig_idx, term), emb_match in zip(terms_needing_lookup, embedding_matches):
                if emb_match is not None:
                    logger.debug(
                        f"Embedding match: '{term}' -> '{emb_match.canonical}' "
                        f"(score={emb_match.score:.3f}, matched='{emb_match.matched_text}')"
                    )
                    result = NormalizationResult(
                        raw=term,
                        canonical=emb_match.canonical,
                        confidence=emb_match.confidence,
                        cached=False,
                    )
                    results[orig_idx] = result
                    self._cache.set_normalized(result)
                else:
                    # Still needs API lookup
                    terms_for_api.append((orig_idx, term))
        else:
            # No embeddings available, all go to API
            terms_for_api = terms_needing_lookup

        # If dry_run or no API needed, fill in placeholders with low confidence
        if dry_run or not terms_for_api:
            for i, result in enumerate(results):
                if result is None:
                    results[i] = NormalizationResult(
                        raw=raw_terms[i],
                        canonical=None,
                        confidence=Confidence.LOW,
                        cached=False,
                    )
            return results

        # Phase 3: Batch API lookup for remaining terms
        if not self._client:
            raise RuntimeError("No API client configured - set ANTHROPIC_API_KEY")

        api_terms = [term for _, term in terms_for_api]
        api_results = self._call_normalize_api(api_terms, category)

        # Merge API results back into results list
        for (orig_idx, _), api_result in zip(terms_for_api, api_results):
            results[orig_idx] = api_result
            self._cache.set_normalized(api_result)

        return results

    def _call_normalize_api(
        self, terms: list[str], category: str | None
    ) -> list[NormalizationResult]:
        """Call Claude API to normalize terms.

        Args:
            terms: List of terms requiring API lookup.
            category: Optional category hint.

        Returns:
            List of NormalizationResult objects from API.
        """
        terms_json = json.dumps(terms, indent=2)
        category_str = category or "auto-detect"

        # Include known canonical names in system prompt for reference
        canonical_reference = get_canonical_names_formatted()
        system_prompt = f"{NORMALIZE_SYSTEM_PROMPT}\n\nKnown canonical equipment names:{canonical_reference}"

        user_prompt = NORMALIZE_USER_PROMPT_TEMPLATE.format(
            category=category_str,
            terms_json=terms_json,
        )

        logger.debug(f"Calling Claude API for {len(terms)} terms")

        response = self._client.messages.create(
            model=self._model,
            max_tokens=2048,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )

        response_text = response.content[0].text.strip()
        logger.debug(f"API response: {response_text}")

        return self._parse_normalize_response(response_text, terms)

    def _parse_normalize_response(
        self, response_text: str, original_terms: list[str]
    ) -> list[NormalizationResult]:
        """Parse Claude API response into NormalizationResult objects.

        Args:
            response_text: Raw response text from Claude.
            original_terms: Original input terms for fallback.

        Returns:
            List of NormalizationResult objects.
        """
        try:
            # Try to extract JSON from response
            if response_text.startswith("["):
                data = json.loads(response_text)
            else:
                # Try to find JSON array in response
                start = response_text.find("[")
                end = response_text.rfind("]") + 1
                if start >= 0 and end > start:
                    data = json.loads(response_text[start:end])
                else:
                    raise ValueError("No JSON array found in response")

            results = []
            for i, item in enumerate(data):
                raw = item.get("raw", original_terms[i] if i < len(original_terms) else "")
                canonical = item.get("canonical")
                conf_str = item.get("confidence", "low").lower()

                try:
                    confidence = Confidence(conf_str)
                except ValueError:
                    confidence = Confidence.LOW

                results.append(
                    NormalizationResult(
                        raw=raw,
                        canonical=canonical,
                        confidence=confidence,
                        cached=False,
                    )
                )

            return results

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            logger.error(f"Failed to parse API response: {e}")
            # Return low-confidence null results on parse failure
            return [
                NormalizationResult(
                    raw=term,
                    canonical=None,
                    confidence=Confidence.LOW,
                    cached=False,
                )
                for term in original_terms
            ]

    def denormalize(
        self,
        canonical_term: str,
        site_id: str,
        dry_run: bool = False,
    ) -> tuple[str, bool]:
        """Convert a canonical term to site-specific format.

        Args:
            canonical_term: The canonical equipment term.
            site_id: The target site identifier.
            dry_run: If True, return canonical term without API call.

        Returns:
            Tuple of (site_term, cached) where cached indicates cache hit.
        """
        # Check cache first
        cached = self._cache.get_denormalized(canonical_term, site_id)
        if cached is not None:
            return (cached, True)

        if dry_run:
            return (canonical_term, False)

        if not self._client:
            raise RuntimeError("No API client configured - set ANTHROPIC_API_KEY")

        # Call API for site-specific conversion
        site_term = self._call_denormalize_api(canonical_term, site_id)

        # Cache the result
        self._cache.set_denormalized(canonical_term, site_id, site_term)

        return (site_term, False)

    def _call_denormalize_api(self, canonical_term: str, site_id: str) -> str:
        """Call Claude API to convert canonical term to site format.

        Args:
            canonical_term: The canonical equipment term.
            site_id: The target site identifier.

        Returns:
            Site-specific term string.
        """
        site_conventions = get_site_conventions(site_id)

        user_prompt = DENORMALIZE_USER_PROMPT_TEMPLATE.format(
            site_id=site_id,
            canonical_term=canonical_term,
            site_conventions=site_conventions,
        )

        logger.debug(f"Calling Claude API for denormalize: {canonical_term}@{site_id}")

        response = self._client.messages.create(
            model=self._model,
            max_tokens=256,
            system=DENORMALIZE_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )

        site_term = response.content[0].text.strip()
        logger.debug(f"Denormalize result: {site_term}")

        return site_term
