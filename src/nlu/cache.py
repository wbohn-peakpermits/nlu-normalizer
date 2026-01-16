"""Caching layer for NLU Normalizer.

Dict-based cache with Redis-swappable interface.
"""

import logging
from abc import ABC, abstractmethod
from typing import Any

from .models import CacheStats, Confidence, NormalizationResult

logger = logging.getLogger(__name__)


class CacheBackend(ABC):
    """Abstract base class for cache backends."""

    @abstractmethod
    def get(self, key: str) -> Any | None:
        """Get value from cache."""
        pass

    @abstractmethod
    def set(self, key: str, value: Any) -> None:
        """Set value in cache."""
        pass

    @abstractmethod
    def exists(self, key: str) -> bool:
        """Check if key exists in cache."""
        pass

    @abstractmethod
    def clear(self) -> None:
        """Clear all cache entries."""
        pass


class DictCache(CacheBackend):
    """Simple dict-based cache implementation."""

    def __init__(self) -> None:
        self._cache: dict[str, Any] = {}

    def get(self, key: str) -> Any | None:
        return self._cache.get(key)

    def set(self, key: str, value: Any) -> None:
        self._cache[key] = value

    def exists(self, key: str) -> bool:
        return key in self._cache

    def clear(self) -> None:
        self._cache.clear()

    def __len__(self) -> int:
        return len(self._cache)


class NormalizationCache:
    """Cache manager for normalization operations.

    Manages two separate caches:
    - Normalize cache: raw_term -> NormalizationResult
    - Denormalize cache: (canonical_term, site_id) -> site_term
    """

    def __init__(self, backend: CacheBackend | None = None) -> None:
        self._backend = backend or DictCache()
        self._stats = CacheStats()

    @property
    def stats(self) -> CacheStats:
        return self._stats

    def _normalize_key(self, raw_term: str) -> str:
        """Generate cache key for normalization."""
        return f"norm:{raw_term.lower().strip()}"

    def _denormalize_key(self, canonical_term: str, site_id: str) -> str:
        """Generate cache key for denormalization."""
        return f"denorm:{canonical_term.lower().strip()}:{site_id.lower().strip()}"

    def get_normalized(self, raw_term: str) -> NormalizationResult | None:
        """Get cached normalization result.

        Args:
            raw_term: The raw term to look up.

        Returns:
            Cached NormalizationResult or None if not cached.
        """
        key = self._normalize_key(raw_term)
        cached = self._backend.get(key)

        if cached is not None:
            self._stats.normalize_hits += 1
            logger.debug(f"Cache HIT for normalize: {raw_term}")
            # Return with cached=True flag
            return NormalizationResult(
                raw=raw_term,
                canonical=cached["canonical"],
                confidence=Confidence(cached["confidence"]),
                cached=True,
            )

        self._stats.normalize_misses += 1
        logger.debug(f"Cache MISS for normalize: {raw_term}")
        return None

    def set_normalized(self, result: NormalizationResult) -> None:
        """Cache a normalization result.

        Args:
            result: The normalization result to cache.
        """
        key = self._normalize_key(result.raw)
        self._backend.set(
            key,
            {
                "canonical": result.canonical,
                "confidence": result.confidence.value,
            },
        )
        logger.debug(f"Cached normalize: {result.raw} -> {result.canonical}")

    def get_denormalized(self, canonical_term: str, site_id: str) -> str | None:
        """Get cached denormalization result.

        Args:
            canonical_term: The canonical term.
            site_id: The target site ID.

        Returns:
            Cached site-specific term or None if not cached.
        """
        key = self._denormalize_key(canonical_term, site_id)
        cached = self._backend.get(key)

        if cached is not None:
            self._stats.denormalize_hits += 1
            logger.debug(f"Cache HIT for denormalize: {canonical_term}@{site_id}")
            return cached

        self._stats.denormalize_misses += 1
        logger.debug(f"Cache MISS for denormalize: {canonical_term}@{site_id}")
        return None

    def set_denormalized(
        self, canonical_term: str, site_id: str, site_term: str
    ) -> None:
        """Cache a denormalization result.

        Args:
            canonical_term: The canonical term.
            site_id: The target site ID.
            site_term: The site-specific term to cache.
        """
        key = self._denormalize_key(canonical_term, site_id)
        self._backend.set(key, site_term)
        logger.debug(f"Cached denormalize: {canonical_term}@{site_id} -> {site_term}")

    def clear(self) -> None:
        """Clear all cache entries and reset stats."""
        self._backend.clear()
        self._stats = CacheStats()
        logger.info("Cache cleared")
