"""Embedding-based semantic matching for equipment names.

This module provides fuzzy matching using sentence transformer embeddings,
sitting between exact alias lookup and Claude API calls in the normalization pipeline.
"""

import logging
import os
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import numpy as np
    from sentence_transformers import SentenceTransformer

from .canonical_terms import ALL_EQUIPMENT
from .models import Confidence

logger = logging.getLogger(__name__)

# Default configuration
DEFAULT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
DEFAULT_THRESHOLD_HIGH = 0.85
DEFAULT_THRESHOLD_MEDIUM = 0.70


@dataclass
class EmbeddingMatch:
    """Result of an embedding-based match."""

    canonical: str
    score: float
    confidence: Confidence
    matched_text: str  # The alias or canonical name that matched


def _detect_device() -> str:
    """Auto-detect the best available device for embedding computation.

    Returns:
        Device string: 'cuda', 'mps', or 'cpu'.
    """
    try:
        import torch

        if torch.cuda.is_available():
            logger.info("CUDA available, using GPU")
            return "cuda"
        if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            logger.info("MPS available, using Apple Silicon GPU")
            return "mps"
    except ImportError:
        pass

    logger.info("No GPU available, using CPU")
    return "cpu"


class EmbeddingMatcher:
    """Semantic matcher using sentence transformer embeddings.

    Pre-computes embeddings for all canonical terms and aliases at load time,
    then uses cosine similarity for fast matching.
    """

    def __init__(
        self,
        model_name: str = DEFAULT_MODEL,
        device: str | None = None,
        threshold_high: float = DEFAULT_THRESHOLD_HIGH,
        threshold_medium: float = DEFAULT_THRESHOLD_MEDIUM,
    ) -> None:
        """Initialize the embedding matcher.

        Args:
            model_name: Sentence transformer model to use.
            device: Device to use ('cuda', 'mps', 'cpu', or None for auto-detect).
            threshold_high: Score threshold for HIGH confidence (default 0.85).
            threshold_medium: Minimum score threshold for any match (default 0.70).
        """
        self._model_name = model_name
        self._device = device or "auto"
        self._threshold_high = threshold_high
        self._threshold_medium = threshold_medium

        self._model: "SentenceTransformer | None" = None
        self._embeddings: "np.ndarray | None" = None
        self._index_to_canonical: list[str] = []
        self._index_to_text: list[str] = []
        self._loaded = False

    @property
    def is_loaded(self) -> bool:
        """Check if the model and embeddings are loaded."""
        return self._loaded

    @property
    def device(self) -> str:
        """Get the device being used."""
        return self._device

    @property
    def model_name(self) -> str:
        """Get the model name."""
        return self._model_name

    def load(self) -> None:
        """Load the model and pre-compute embeddings for all canonical terms.

        This should be called once at startup. It loads the sentence transformer
        model and computes embeddings for all canonical names and their aliases.
        """
        if self._loaded:
            return

        try:
            from sentence_transformers import SentenceTransformer
            import numpy as np
        except ImportError as e:
            logger.error(
                f"sentence-transformers not installed: {e}. "
                "Install with: pip install sentence-transformers torch"
            )
            raise RuntimeError(
                "sentence-transformers package required for embedding matching"
            ) from e

        # Auto-detect device if needed
        if self._device == "auto":
            self._device = _detect_device()

        logger.info(f"Loading embedding model {self._model_name} on {self._device}")
        self._model = SentenceTransformer(self._model_name, device=self._device)

        # Build list of all texts to embed (canonical names + aliases)
        texts_to_embed: list[str] = []
        self._index_to_canonical = []
        self._index_to_text = []

        for equipment in ALL_EQUIPMENT:
            canonical = equipment["canonical"]

            # Add canonical name
            texts_to_embed.append(canonical)
            self._index_to_canonical.append(canonical)
            self._index_to_text.append(canonical)

            # Add aliases
            for alias in equipment.get("aliases", []):
                texts_to_embed.append(alias)
                self._index_to_canonical.append(canonical)
                self._index_to_text.append(alias)

        logger.info(f"Computing embeddings for {len(texts_to_embed)} terms")
        self._embeddings = self._model.encode(
            texts_to_embed,
            convert_to_numpy=True,
            normalize_embeddings=True,  # For cosine similarity via dot product
            show_progress_bar=False,
        )

        self._loaded = True
        logger.info(
            f"Embedding matcher loaded: {len(texts_to_embed)} terms, "
            f"device={self._device}"
        )

    def find_match(self, query: str) -> EmbeddingMatch | None:
        """Find the best matching canonical term for a query.

        Args:
            query: Raw equipment name to match.

        Returns:
            EmbeddingMatch if a match above threshold is found, None otherwise.
        """
        matches = self.batch_find_matches([query])
        return matches[0] if matches else None

    def batch_find_matches(self, queries: list[str]) -> list[EmbeddingMatch | None]:
        """Find best matches for multiple queries in a batch.

        Args:
            queries: List of raw equipment names to match.

        Returns:
            List of EmbeddingMatch objects (or None for no match) for each query.
        """
        if not self._loaded:
            raise RuntimeError("EmbeddingMatcher not loaded. Call load() first.")

        if not queries:
            return []

        import numpy as np

        # Encode all queries at once
        query_embeddings = self._model.encode(
            queries,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )

        # Compute similarities (dot product of normalized vectors = cosine similarity)
        similarities = np.dot(query_embeddings, self._embeddings.T)

        results: list[EmbeddingMatch | None] = []
        for i, query in enumerate(queries):
            best_idx = int(np.argmax(similarities[i]))
            best_score = float(similarities[i, best_idx])

            if best_score < self._threshold_medium:
                results.append(None)
                continue

            confidence = (
                Confidence.HIGH if best_score >= self._threshold_high else Confidence.MEDIUM
            )

            results.append(
                EmbeddingMatch(
                    canonical=self._index_to_canonical[best_idx],
                    score=best_score,
                    confidence=confidence,
                    matched_text=self._index_to_text[best_idx],
                )
            )

        return results


# Global singleton for the embedding matcher
_embedding_matcher: EmbeddingMatcher | None = None


def create_embedding_matcher() -> EmbeddingMatcher | None:
    """Create and load an embedding matcher from environment configuration.

    Environment variables:
        NLU_EMBEDDINGS_ENABLED: Enable/disable embeddings (default: true)
        NLU_EMBEDDING_MODEL: Model name (default: sentence-transformers/all-MiniLM-L6-v2)
        NLU_DEVICE: Device to use (default: auto)
        NLU_EMBEDDING_THRESHOLD_HIGH: High confidence threshold (default: 0.85)
        NLU_EMBEDDING_THRESHOLD_MEDIUM: Medium confidence threshold (default: 0.70)

    Returns:
        Loaded EmbeddingMatcher, or None if embeddings are disabled or unavailable.
    """
    global _embedding_matcher

    # Check if embeddings are enabled
    enabled_str = os.getenv("NLU_EMBEDDINGS_ENABLED", "true").lower()
    if enabled_str not in ("true", "1", "yes"):
        logger.info("Embedding matching disabled via NLU_EMBEDDINGS_ENABLED")
        return None

    # Return cached matcher if already created
    if _embedding_matcher is not None:
        return _embedding_matcher

    # Read configuration from environment
    model_name = os.getenv("NLU_EMBEDDING_MODEL", DEFAULT_MODEL)
    device = os.getenv("NLU_DEVICE", "auto")
    threshold_high = float(os.getenv("NLU_EMBEDDING_THRESHOLD_HIGH", str(DEFAULT_THRESHOLD_HIGH)))
    threshold_medium = float(os.getenv("NLU_EMBEDDING_THRESHOLD_MEDIUM", str(DEFAULT_THRESHOLD_MEDIUM)))

    try:
        matcher = EmbeddingMatcher(
            model_name=model_name,
            device=device,
            threshold_high=threshold_high,
            threshold_medium=threshold_medium,
        )
        matcher.load()
        _embedding_matcher = matcher
        return matcher
    except RuntimeError as e:
        logger.warning(f"Could not load embedding matcher: {e}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error loading embedding matcher: {e}")
        return None


def get_embedding_matcher() -> EmbeddingMatcher | None:
    """Get the global embedding matcher instance.

    Returns:
        The cached EmbeddingMatcher, or None if not available.
    """
    return _embedding_matcher
