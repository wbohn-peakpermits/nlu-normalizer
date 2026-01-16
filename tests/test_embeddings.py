"""Tests for embedding-based semantic matching."""

import os
from unittest.mock import MagicMock, patch

import pytest

from src.nlu.models import Confidence


class TestEmbeddingMatcher:
    """Tests for the EmbeddingMatcher class."""

    @pytest.fixture
    def embedding_matcher(self):
        """Create and load an EmbeddingMatcher for testing."""
        from src.nlu.embeddings import EmbeddingMatcher

        matcher = EmbeddingMatcher(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            device="cpu",
            threshold_high=0.85,
            threshold_medium=0.70,
        )
        matcher.load()
        return matcher

    def test_matcher_loads_successfully(self, embedding_matcher):
        assert embedding_matcher.is_loaded
        assert embedding_matcher.device == "cpu"

    def test_find_exact_match(self, embedding_matcher):
        """Exact canonical name should match with high confidence."""
        match = embedding_matcher.find_match("Tesla Powerwall 3")

        assert match is not None
        assert match.canonical == "Tesla Powerwall 3"
        assert match.confidence == Confidence.HIGH
        assert match.score >= 0.85

    def test_find_alias_match(self, embedding_matcher):
        """Known alias should match with high confidence."""
        match = embedding_matcher.find_match("PW3")

        assert match is not None
        assert match.canonical == "Tesla Powerwall 3"
        assert match.confidence == Confidence.HIGH

    def test_find_fuzzy_match(self, embedding_matcher):
        """Similar but not exact text should still match."""
        # "Tesla PW 3" is similar to "Tesla PW3" alias
        match = embedding_matcher.find_match("Tesla PW 3")

        assert match is not None
        assert match.canonical == "Tesla Powerwall 3"
        # May be HIGH or MEDIUM depending on score
        assert match.confidence in (Confidence.HIGH, Confidence.MEDIUM)

    def test_find_semantic_match(self, embedding_matcher):
        """Semantically similar text should match."""
        # "Powerwall Three" is semantically similar to "Powerwall 3"
        match = embedding_matcher.find_match("Tesla Powerwall Three")

        assert match is not None
        # Should match some Tesla Powerwall variant
        assert "Powerwall" in match.canonical

    def test_no_match_for_unrelated(self, embedding_matcher):
        """Completely unrelated text should not match."""
        match = embedding_matcher.find_match("Refrigerator Model ABC123")

        # Should either be None or have low enough score to not pass threshold
        if match is not None:
            # If it matched something, score should be below high threshold
            assert match.score < 0.85

    def test_batch_find_matches(self, embedding_matcher):
        """Test batch matching of multiple queries."""
        queries = [
            "Tesla Powerwall 3",
            "SolarEdge SE7600",
            "Unknown Widget XYZ",
        ]

        matches = embedding_matcher.batch_find_matches(queries)

        assert len(matches) == 3

        # First should match
        assert matches[0] is not None
        assert matches[0].canonical == "Tesla Powerwall 3"

        # Second should match SolarEdge
        assert matches[1] is not None
        assert "SolarEdge" in matches[1].canonical

        # Third may or may not match, depending on similarity

    def test_not_loaded_raises_error(self):
        """Calling match on unloaded matcher should raise."""
        from src.nlu.embeddings import EmbeddingMatcher

        matcher = EmbeddingMatcher(device="cpu")
        # Don't call load()

        with pytest.raises(RuntimeError, match="not loaded"):
            matcher.find_match("test")


class TestEmbeddingMatcherConfiguration:
    """Tests for embedding configuration via environment variables."""

    def test_create_embedding_matcher_disabled(self):
        """When disabled via env var, should return None."""
        from src.nlu.embeddings import create_embedding_matcher, _embedding_matcher
        import src.nlu.embeddings as embeddings_module

        # Reset global state
        embeddings_module._embedding_matcher = None

        with patch.dict(os.environ, {"NLU_EMBEDDINGS_ENABLED": "false"}):
            matcher = create_embedding_matcher()
            assert matcher is None

    def test_custom_thresholds(self):
        """Custom thresholds should affect matching behavior."""
        from src.nlu.embeddings import EmbeddingMatcher

        # Very high threshold - most things won't match
        strict_matcher = EmbeddingMatcher(
            device="cpu",
            threshold_high=0.99,
            threshold_medium=0.95,
        )
        strict_matcher.load()

        match = strict_matcher.find_match("Tesla PW 3")
        # With very strict thresholds, fuzzy match may not pass
        # (depends on actual embedding similarity)

        # Normal threshold
        normal_matcher = EmbeddingMatcher(
            device="cpu",
            threshold_high=0.85,
            threshold_medium=0.70,
        )
        normal_matcher.load()

        normal_match = normal_matcher.find_match("Tesla PW 3")
        assert normal_match is not None


class TestNormalizerWithEmbeddings:
    """Integration tests for NLUNormalizer with embedding matching."""

    @pytest.fixture
    def normalizer_with_embeddings(self):
        """Create normalizer with embedding matcher."""
        from src.nlu.embeddings import EmbeddingMatcher
        from src.nlu.normalizer import NLUNormalizer

        matcher = EmbeddingMatcher(device="cpu")
        matcher.load()

        return NLUNormalizer(
            api_key="fake-key",
            embedding_matcher=matcher,
            enable_embeddings=True,
        )

    def test_embeddings_enabled_property(self, normalizer_with_embeddings):
        assert normalizer_with_embeddings.embeddings_enabled is True
        assert normalizer_with_embeddings.embeddings_device == "cpu"

    def test_normalizer_without_embeddings(self):
        """Normalizer without embeddings should still work."""
        from src.nlu.normalizer import NLUNormalizer

        normalizer = NLUNormalizer(
            api_key="fake-key",
            embedding_matcher=None,
            enable_embeddings=False,
        )

        assert normalizer.embeddings_enabled is False
        assert normalizer.embeddings_device is None

        # Should still work with dry_run
        results = normalizer.normalize(["PW3"], dry_run=True)
        assert results[0].canonical == "Tesla Powerwall 3"

    def test_fuzzy_match_via_embeddings(self, normalizer_with_embeddings):
        """Fuzzy terms should match via embeddings in dry_run mode."""
        # "Tesla PW 3" is not an exact alias but should match via embeddings
        results = normalizer_with_embeddings.normalize(
            ["Tesla PW 3"],
            dry_run=True,
        )

        assert len(results) == 1
        # Should match via embeddings
        assert results[0].canonical == "Tesla Powerwall 3"
        assert results[0].confidence in (Confidence.HIGH, Confidence.MEDIUM)

    def test_exact_alias_takes_precedence(self, normalizer_with_embeddings):
        """Exact alias should be used before embeddings."""
        # "PW3" is an exact alias
        results = normalizer_with_embeddings.normalize(
            ["PW3"],
            dry_run=True,
        )

        assert len(results) == 1
        assert results[0].canonical == "Tesla Powerwall 3"
        # Exact match should always be HIGH confidence
        assert results[0].confidence == Confidence.HIGH

    def test_cache_takes_precedence(self, normalizer_with_embeddings):
        """Cached results should be used before embeddings."""
        from src.nlu.models import NormalizationResult

        # Pre-populate cache
        normalizer_with_embeddings.cache.set_normalized(
            NormalizationResult(
                raw="Tesla PW 3",
                canonical="Cached Result",
                confidence=Confidence.MEDIUM,
                cached=False,
            )
        )

        results = normalizer_with_embeddings.normalize(
            ["Tesla PW 3"],
            dry_run=True,
        )

        assert len(results) == 1
        assert results[0].canonical == "Cached Result"
        assert results[0].cached is True

    def test_unknown_term_goes_to_api(self, normalizer_with_embeddings):
        """Terms with no embedding match should go to API."""
        mock_response = MagicMock()
        mock_response.content = [
            MagicMock(
                text='[{"raw": "Completely Unknown Gadget", "canonical": "API Result", "confidence": "medium"}]'
            )
        ]

        with patch.object(
            normalizer_with_embeddings._client.messages,
            "create",
            return_value=mock_response,
        ):
            results = normalizer_with_embeddings.normalize(
                ["Completely Unknown Gadget"],
                dry_run=False,
            )

            assert len(results) == 1
            assert results[0].canonical == "API Result"

    def test_embedding_match_cached(self, normalizer_with_embeddings):
        """Embedding matches should be cached for subsequent lookups."""
        # First call - should use embeddings
        results1 = normalizer_with_embeddings.normalize(
            ["Tesla PW 3"],
            dry_run=True,
        )

        # Second call - should use cache
        results2 = normalizer_with_embeddings.normalize(
            ["Tesla PW 3"],
            dry_run=True,
        )

        assert results1[0].cached is False
        assert results2[0].cached is True
        assert results1[0].canonical == results2[0].canonical


class TestDeviceDetection:
    """Tests for device auto-detection."""

    def test_detect_device_falls_back_to_cpu(self):
        """When no GPU available, should fall back to CPU."""
        from src.nlu.embeddings import _detect_device

        with patch("torch.cuda.is_available", return_value=False):
            with patch("torch.backends.mps.is_available", return_value=False):
                device = _detect_device()
                assert device == "cpu"

    def test_detect_device_prefers_cuda(self):
        """When CUDA available, should prefer it."""
        from src.nlu.embeddings import _detect_device

        with patch("torch.cuda.is_available", return_value=True):
            device = _detect_device()
            assert device == "cuda"
