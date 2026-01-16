"""Tests for the core normalizer logic."""

from unittest.mock import MagicMock, patch

import pytest

from src.nlu.cache import NormalizationCache
from src.nlu.canonical_terms import find_by_alias, get_equipment_by_category
from src.nlu.models import Confidence, NormalizationResult
from src.nlu.normalizer import NLUNormalizer


class TestCanonicalTerms:
    """Tests for canonical_terms module."""

    def test_find_by_alias_exact_match(self):
        result = find_by_alias("Tesla Powerwall 3")
        assert result is not None
        assert result["canonical"] == "Tesla Powerwall 3"

    def test_find_by_alias_alias_match(self):
        result = find_by_alias("PW3")
        assert result is not None
        assert result["canonical"] == "Tesla Powerwall 3"

    def test_find_by_alias_case_insensitive(self):
        result = find_by_alias("tesla powerwall 3")
        assert result is not None
        assert result["canonical"] == "Tesla Powerwall 3"

    def test_find_by_alias_not_found(self):
        result = find_by_alias("Unknown Equipment XYZ")
        assert result is None

    def test_get_equipment_by_category_inverter(self):
        inverters = get_equipment_by_category("inverter")
        assert len(inverters) > 0
        assert all(e["category"] == "inverter" for e in inverters)

    def test_get_equipment_by_category_module(self):
        modules = get_equipment_by_category("module")
        assert len(modules) > 0
        assert all(e["category"] == "module" for e in modules)


class TestNLUNormalizerLocalLookup:
    """Tests for NLUNormalizer local lookups (no API calls)."""

    def test_normalize_local_alias_match(self):
        normalizer = NLUNormalizer(api_key="fake-key")

        results = normalizer.normalize(["PW3"], dry_run=True)

        assert len(results) == 1
        assert results[0].raw == "PW3"
        assert results[0].canonical == "Tesla Powerwall 3"
        assert results[0].confidence == Confidence.HIGH

    def test_normalize_dry_run_unknown(self):
        normalizer = NLUNormalizer(api_key="fake-key")

        results = normalizer.normalize(["Unknown Widget 9000"], dry_run=True)

        assert len(results) == 1
        assert results[0].raw == "Unknown Widget 9000"
        assert results[0].canonical is None
        assert results[0].confidence == Confidence.LOW

    def test_normalize_batch_mixed(self):
        normalizer = NLUNormalizer(api_key="fake-key")

        results = normalizer.normalize(
            ["Tesla Powerwall 3", "Unknown Thing", "IQ8+"],
            dry_run=True,
        )

        assert len(results) == 3
        # Known term
        assert results[0].canonical == "Tesla Powerwall 3"
        assert results[0].confidence == Confidence.HIGH
        # Unknown term
        assert results[1].canonical is None
        assert results[1].confidence == Confidence.LOW
        # Known alias
        assert results[2].canonical == "Enphase IQ8+"
        assert results[2].confidence == Confidence.HIGH

    def test_normalize_caches_results(self):
        cache = NormalizationCache()
        normalizer = NLUNormalizer(api_key="fake-key", cache=cache)

        # First call - should cache the result
        normalizer.normalize(["PW3"], dry_run=True)

        # Check cache has the result
        cached = cache.get_normalized("PW3")
        assert cached is not None
        assert cached.canonical == "Tesla Powerwall 3"

    def test_normalize_returns_cached(self):
        cache = NormalizationCache()
        normalizer = NLUNormalizer(api_key="fake-key", cache=cache)

        # Pre-populate cache
        cache.set_normalized(
            NormalizationResult(
                raw="custom term",
                canonical="Custom Canonical",
                confidence=Confidence.MEDIUM,
                cached=False,
            )
        )

        # Should return cached result
        results = normalizer.normalize(["custom term"], dry_run=True)

        assert len(results) == 1
        assert results[0].canonical == "Custom Canonical"
        assert results[0].cached is True


class TestNLUNormalizerWithAPI:
    """Tests for NLUNormalizer with mocked API calls."""

    def test_normalize_calls_api_for_unknown(self):
        normalizer = NLUNormalizer(api_key="fake-key")

        mock_response = MagicMock()
        mock_response.content = [
            MagicMock(
                text='[{"raw": "Some New Panel", "canonical": "NewCo Panel 400", "confidence": "medium"}]'
            )
        ]

        with patch.object(normalizer._client.messages, "create", return_value=mock_response):
            results = normalizer.normalize(["Some New Panel"], dry_run=False)

            assert len(results) == 1
            assert results[0].canonical == "NewCo Panel 400"
            assert results[0].confidence == Confidence.MEDIUM

    def test_normalize_api_error_handling(self):
        normalizer = NLUNormalizer(api_key="fake-key")

        mock_response = MagicMock()
        mock_response.content = [MagicMock(text="invalid json response")]

        with patch.object(normalizer._client.messages, "create", return_value=mock_response):
            results = normalizer.normalize(["Bad Term"], dry_run=False)

            # Should return low confidence null result on parse failure
            assert len(results) == 1
            assert results[0].canonical is None
            assert results[0].confidence == Confidence.LOW

    def test_denormalize_dry_run(self):
        normalizer = NLUNormalizer(api_key="fake-key")

        site_term, cached = normalizer.denormalize(
            canonical_term="Tesla Powerwall 3",
            site_id="sce",
            dry_run=True,
        )

        # Dry run should return canonical term unchanged
        assert site_term == "Tesla Powerwall 3"
        assert cached is False

    def test_denormalize_caches_result(self):
        normalizer = NLUNormalizer(api_key="fake-key")

        mock_response = MagicMock()
        mock_response.content = [MagicMock(text="Tesla PW3 (SCE Format)")]

        with patch.object(normalizer._client.messages, "create", return_value=mock_response):
            # First call - API
            site_term1, cached1 = normalizer.denormalize("Tesla Powerwall 3", "sce")
            assert site_term1 == "Tesla PW3 (SCE Format)"
            assert cached1 is False

            # Second call - should be cached
            site_term2, cached2 = normalizer.denormalize("Tesla Powerwall 3", "sce")
            assert site_term2 == "Tesla PW3 (SCE Format)"
            assert cached2 is True


class TestNLUNormalizerNoAPIKey:
    """Tests for NLUNormalizer without API key."""

    def test_normalize_no_api_key_dry_run_works(self):
        normalizer = NLUNormalizer(api_key=None)

        # Dry run should still work
        results = normalizer.normalize(["PW3"], dry_run=True)
        assert results[0].canonical == "Tesla Powerwall 3"

    def test_normalize_no_api_key_raises(self):
        normalizer = NLUNormalizer(api_key=None)

        with pytest.raises(RuntimeError, match="No API client configured"):
            normalizer.normalize(["Unknown Term"], dry_run=False)

    def test_denormalize_no_api_key_raises(self):
        normalizer = NLUNormalizer(api_key=None)

        with pytest.raises(RuntimeError, match="No API client configured"):
            normalizer.denormalize("Tesla Powerwall 3", "sce", dry_run=False)
