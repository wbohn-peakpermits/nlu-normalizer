# NLU Normalizer

REST API service for solar equipment name standardization. Converts raw equipment names from various sources (PDFs, user input) to canonical forms, and converts canonical forms to site-specific formats for permit filing.

## Data Flow

```
PDF → Claude extract → .json (raw) → NLU API normalize → .json (canonical) → Playwright → NLU API denormalize → site input
```

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Set API key
export ANTHROPIC_API_KEY=your-key-here

# Run locally
uvicorn src.nlu.api:app --reload

# Run tests
pytest
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/normalize` | Batch normalize raw terms → canonical |
| POST | `/denormalize` | Convert canonical → site-specific term |
| GET | `/health` | Health check for k8s probes |
| GET | `/cache/stats` | Cache hit/miss statistics |
| POST | `/cache/clear` | Clear all cache entries |

### Normalize

```bash
curl -X POST http://localhost:8000/normalize \
  -H "Content-Type: application/json" \
  -d '{"terms": ["Tesla Powerwall 3", "QCells Q.TRON 430"], "dry_run": true}'
```

Response:
```json
{
  "results": [
    {"raw": "Tesla Powerwall 3", "canonical": "Tesla Powerwall 3", "confidence": "high", "cached": false},
    {"raw": "QCells Q.TRON 430", "canonical": "QCells Q.TRON BLK M-G2+ 430", "confidence": "high", "cached": false}
  ]
}
```

### Denormalize

```bash
curl -X POST http://localhost:8000/denormalize \
  -H "Content-Type: application/json" \
  -d '{"canonical_term": "Tesla Powerwall 3", "site_id": "sce"}'
```

## Kubernetes Deployment

```bash
# Create secret for API key
kubectl create secret generic anthropic-api-key --from-literal=api-key=YOUR_KEY

# Apply manifests
kubectl apply -f k8s/

# Verify deployment
kubectl get pods -l app=nlu-normalizer
```

The service deploys to the extraction node (`node-role: extraction`).

## Architecture

- **api.py**: FastAPI application with REST endpoints
- **normalizer.py**: Core normalization logic with Claude API integration
- **cache.py**: Dict-based cache (Redis-swappable interface)
- **prompts.py**: Claude prompt templates
- **canonical_terms.py**: Seed equipment data with aliases
- **models.py**: Pydantic request/response models

## Adding Equipment

Edit `src/nlu/canonical_terms.py` to add new equipment:

```python
{
    "canonical": "NewCo Panel 500",
    "manufacturer": "NewCo",
    "model": "Panel 500",
    "model_number": "NC-500",
    "power_kw": 0.5,
    "category": "module",
    "aliases": ["NewCo 500", "NC Panel 500"],
}
```
