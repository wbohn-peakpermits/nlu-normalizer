"""FastAPI application for NLU Normalizer service."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from . import __version__
from .embeddings import create_embedding_matcher
from .models import (
    CacheStatsResponse,
    DenormalizeRequest,
    DenormalizeResponse,
    HealthResponse,
    NormalizeRequest,
    NormalizeResponse,
)
from .normalizer import NLUNormalizer

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Global normalizer instance
normalizer: NLUNormalizer | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    global normalizer
    logger.info("Starting NLU Normalizer service")

    # Try to initialize embedding matcher
    embedding_matcher = None
    try:
        embedding_matcher = create_embedding_matcher()
        if embedding_matcher:
            logger.info(
                f"Embedding matcher loaded: model={embedding_matcher.model_name}, "
                f"device={embedding_matcher.device}"
            )
    except Exception as e:
        logger.warning(f"Could not initialize embedding matcher: {e}")

    normalizer = NLUNormalizer(embedding_matcher=embedding_matcher)
    yield
    logger.info("Shutting down NLU Normalizer service")


app = FastAPI(
    title="NLU Normalizer",
    description="Equipment name normalization service for solar permit automation",
    version=__version__,
    lifespan=lifespan,
)


@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Health check endpoint for Kubernetes probes."""
    return HealthResponse(
        status="healthy",
        version=__version__,
        embeddings_enabled=normalizer.embeddings_enabled if normalizer else False,
        embeddings_device=normalizer.embeddings_device if normalizer else None,
    )


@app.post("/normalize", response_model=NormalizeResponse)
async def normalize(request: NormalizeRequest) -> NormalizeResponse:
    """Batch normalize raw equipment terms to canonical forms.

    Args:
        request: NormalizeRequest with terms, optional category, and dry_run flag.

    Returns:
        NormalizeResponse with list of normalization results.
    """
    if normalizer is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    try:
        logger.info(
            f"Normalize request: {len(request.terms)} terms, "
            f"category={request.category}, dry_run={request.dry_run}"
        )

        results = normalizer.normalize(
            raw_terms=request.terms,
            category=request.category,
            dry_run=request.dry_run,
        )

        return NormalizeResponse(results=results)

    except RuntimeError as e:
        logger.error(f"Normalize error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error in normalize: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.post("/denormalize", response_model=DenormalizeResponse)
async def denormalize(request: DenormalizeRequest) -> DenormalizeResponse:
    """Convert a canonical term to site-specific format.

    Args:
        request: DenormalizeRequest with canonical_term, site_id, and dry_run flag.

    Returns:
        DenormalizeResponse with site-specific term.
    """
    if normalizer is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    try:
        logger.info(
            f"Denormalize request: {request.canonical_term} -> {request.site_id}, "
            f"dry_run={request.dry_run}"
        )

        site_term, cached = normalizer.denormalize(
            canonical_term=request.canonical_term,
            site_id=request.site_id,
            dry_run=request.dry_run,
        )

        return DenormalizeResponse(site_term=site_term, cached=cached)

    except RuntimeError as e:
        logger.error(f"Denormalize error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error in denormalize: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/cache/stats", response_model=CacheStatsResponse)
async def cache_stats() -> CacheStatsResponse:
    """Get cache hit/miss statistics.

    Returns:
        CacheStatsResponse with normalize and denormalize stats.
    """
    if normalizer is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    stats = normalizer.cache.stats.as_dict()
    return CacheStatsResponse(**stats)


@app.post("/cache/clear")
async def cache_clear() -> dict:
    """Clear all cache entries.

    Returns:
        Confirmation message.
    """
    if normalizer is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    normalizer.cache.clear()
    return {"message": "Cache cleared"}
