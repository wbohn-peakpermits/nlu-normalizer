# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Run development server (auto-reload)
uvicorn src.nlu.api:app --reload

# Run all tests
pytest

# Run a single test file
pytest tests/test_api.py

# Run a single test
pytest tests/test_api.py::TestNormalizeEndpoint::test_normalize_single_term

# Install dependencies
pip install -r requirements.txt

# Docker build
docker build -t nlu-normalizer .
```

## Architecture

NLU Normalizer is a REST API service that standardizes solar equipment names. The primary workflow is:

1. **Normalize**: Raw equipment names (from PDFs, user input) → canonical forms
2. **Denormalize**: Canonical forms → site-specific formats for permit filing

### Request Flow

```
POST /normalize
    → NLUNormalizer.normalize()
        → Check cache (NormalizationCache)
        → Check local aliases (canonical_terms.py)
        → If still unknown: Claude API call (prompts.py templates)
        → Cache result
```

### Key Design Decisions

- **Two-phase normalization**: Local alias lookup first (fast, free), then Claude API for unknowns
- **dry_run mode**: Returns local lookups only, no API calls - useful for testing/previewing
- **Cache abstraction**: `CacheBackend` ABC allows swapping dict cache for Redis
- **Site-specific denormalization**: Different utility sites (SCE, LADWP, PG&E, SDG&E) have different naming conventions defined in `prompts.py`

## Adding New Equipment

Edit `src/nlu/canonical_terms.py` and add to the appropriate list (`INVERTERS`, `MODULES`, or `BATTERIES`). Include common aliases for local matching before API fallback.

## Environment

Requires `ANTHROPIC_API_KEY` environment variable for API calls. Without it, only local alias lookups work.
