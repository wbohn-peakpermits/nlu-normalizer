"""Pydantic request/response models for NLU Normalizer API."""

from dataclasses import dataclass
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class Confidence(str, Enum):
    """Confidence level for normalization results."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class NormalizeRequest(BaseModel):
    """Request model for batch normalization."""

    terms: list[str] = Field(..., min_length=1, description="Raw terms to normalize")
    category: str | None = Field(
        None, description="Equipment category hint (inverter, module, battery)"
    )
    dry_run: bool = Field(
        False, description="If true, show expected mappings without API calls"
    )


class NormalizationResult(BaseModel):
    """Single normalization result."""

    raw: str = Field(..., description="Original input term")
    canonical: str | None = Field(
        None, description="Standardized canonical term, or null if unknown"
    )
    confidence: Confidence = Field(..., description="Confidence level of the mapping")
    cached: bool = Field(False, description="Whether result came from cache")


class NormalizeResponse(BaseModel):
    """Response model for batch normalization."""

    results: list[NormalizationResult]


class DenormalizeRequest(BaseModel):
    """Request model for site-specific denormalization."""

    canonical_term: str = Field(..., description="Canonical equipment term")
    site_id: str = Field(..., description="Target site identifier")
    dry_run: bool = Field(
        False, description="If true, show expected mapping without API calls"
    )


class DenormalizeResponse(BaseModel):
    """Response model for denormalization."""

    site_term: str = Field(..., description="Site-specific term")
    cached: bool = Field(False, description="Whether result came from cache")


class HealthResponse(BaseModel):
    """Health check response."""

    status: Literal["healthy"] = "healthy"
    version: str
    embeddings_enabled: bool = False
    embeddings_device: str | None = None


@dataclass
class CacheStats:
    """Cache statistics."""

    normalize_hits: int = 0
    normalize_misses: int = 0
    denormalize_hits: int = 0
    denormalize_misses: int = 0

    @property
    def normalize_hit_rate(self) -> float:
        total = self.normalize_hits + self.normalize_misses
        return self.normalize_hits / total if total > 0 else 0.0

    @property
    def denormalize_hit_rate(self) -> float:
        total = self.denormalize_hits + self.denormalize_misses
        return self.denormalize_hits / total if total > 0 else 0.0

    def as_dict(self) -> dict:
        return {
            "normalize": {
                "hits": self.normalize_hits,
                "misses": self.normalize_misses,
                "hit_rate": round(self.normalize_hit_rate, 3),
            },
            "denormalize": {
                "hits": self.denormalize_hits,
                "misses": self.denormalize_misses,
                "hit_rate": round(self.denormalize_hit_rate, 3),
            },
        }


class CacheStatsResponse(BaseModel):
    """Cache statistics response."""

    normalize: dict
    denormalize: dict
