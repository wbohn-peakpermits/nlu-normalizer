"""Tests for the caching layer."""

import pytest

from src.nlu.cache import DictCache, NormalizationCache
from src.nlu.models import Confidence, NormalizationResult


class TestDictCache:
    """Tests for DictCache backend."""

    def test_set_and_get(self):
        cache = DictCache()
        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"

    def test_get_nonexistent(self):
        cache = DictCache()
        assert cache.get("nonexistent") is None

    def test_exists(self):
        cache = DictCache()
        cache.set("key1", "value1")
        assert cache.exists("key1") is True
        assert cache.exists("key2") is False

    def test_clear(self):
        cache = DictCache()
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        cache.clear()
        assert cache.get("key1") is None
        assert cache.get("key2") is None
        assert len(cache) == 0


class TestNormalizationCache:
    """Tests for NormalizationCache."""

    def test_normalize_cache_miss(self):
        cache = NormalizationCache()
        result = cache.get_normalized("unknown term")
        assert result is None
        assert cache.stats.normalize_misses == 1
        assert cache.stats.normalize_hits == 0

    def test_normalize_cache_hit(self):
        cache = NormalizationCache()

        # Set a result
        result = NormalizationResult(
            raw="Tesla PW3",
            canonical="Tesla Powerwall 3",
            confidence=Confidence.HIGH,
            cached=False,
        )
        cache.set_normalized(result)

        # Get it back
        cached = cache.get_normalized("Tesla PW3")
        assert cached is not None
        assert cached.canonical == "Tesla Powerwall 3"
        assert cached.confidence == Confidence.HIGH
        assert cached.cached is True
        assert cache.stats.normalize_hits == 1

    def test_normalize_key_normalization(self):
        """Keys should be case-insensitive and trimmed."""
        cache = NormalizationCache()

        result = NormalizationResult(
            raw="Tesla PW3",
            canonical="Tesla Powerwall 3",
            confidence=Confidence.HIGH,
            cached=False,
        )
        cache.set_normalized(result)

        # Should match with different case/spacing
        cached = cache.get_normalized("  TESLA PW3  ")
        assert cached is not None
        assert cached.canonical == "Tesla Powerwall 3"

    def test_denormalize_cache_miss(self):
        cache = NormalizationCache()
        result = cache.get_denormalized("Tesla Powerwall 3", "sce")
        assert result is None
        assert cache.stats.denormalize_misses == 1

    def test_denormalize_cache_hit(self):
        cache = NormalizationCache()

        cache.set_denormalized("Tesla Powerwall 3", "sce", "Tesla PW3 (13.5kWh)")

        result = cache.get_denormalized("Tesla Powerwall 3", "sce")
        assert result == "Tesla PW3 (13.5kWh)"
        assert cache.stats.denormalize_hits == 1

    def test_denormalize_site_specific(self):
        """Different sites should have different cached values."""
        cache = NormalizationCache()

        cache.set_denormalized("Tesla Powerwall 3", "sce", "SCE Format")
        cache.set_denormalized("Tesla Powerwall 3", "pge", "PGE Format")

        assert cache.get_denormalized("Tesla Powerwall 3", "sce") == "SCE Format"
        assert cache.get_denormalized("Tesla Powerwall 3", "pge") == "PGE Format"

    def test_stats_hit_rate(self):
        cache = NormalizationCache()

        # 1 hit, 3 misses = 25% hit rate
        result = NormalizationResult(
            raw="term1", canonical="Canonical 1", confidence=Confidence.HIGH, cached=False
        )
        cache.set_normalized(result)

        cache.get_normalized("term1")  # hit
        cache.get_normalized("term2")  # miss
        cache.get_normalized("term3")  # miss
        cache.get_normalized("term4")  # miss

        assert cache.stats.normalize_hits == 1
        assert cache.stats.normalize_misses == 3
        assert cache.stats.normalize_hit_rate == 0.25

    def test_clear_resets_stats(self):
        cache = NormalizationCache()
        cache.get_normalized("term1")  # miss
        assert cache.stats.normalize_misses == 1

        cache.clear()
        assert cache.stats.normalize_misses == 0
        assert cache.stats.normalize_hits == 0
