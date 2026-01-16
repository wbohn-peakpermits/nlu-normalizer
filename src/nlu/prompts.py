"""Claude prompt templates for equipment name normalization."""

NORMALIZE_SYSTEM_PROMPT = """You are an expert at standardizing solar equipment names into canonical forms.

Your task is to map raw equipment names (from PDFs, user input, etc.) to their canonical forms.

Rules for canonical names:
1. Use official manufacturer naming: "Tesla Powerwall 3" not "Powerwall3" or "Tesla PW3"
2. Include model numbers when part of official name: "SolarEdge SE7600H-US" not just "SolarEdge inverter"
3. For panels/modules, use format: "Manufacturer Model Power" e.g., "QCells Q.TRON BLK M-G2+ 430"
4. For microinverters, include generation: "Enphase IQ8+" not just "Enphase microinverter"
5. Preserve important specs that distinguish models (power rating, battery capacity)

If you cannot confidently identify the equipment:
- Return null for canonical if completely unknown
- Use "low" confidence if your best guess is uncertain
- Use "medium" confidence if you're fairly sure but details may vary
- Use "high" confidence only for exact matches or well-known equipment

Output ONLY valid JSON array, no explanations."""

NORMALIZE_USER_PROMPT_TEMPLATE = """Normalize these equipment terms to canonical forms.

Category hint: {category}

Terms to normalize:
{terms_json}

Respond with a JSON array of objects, one per input term:
[
  {{"raw": "original term", "canonical": "Canonical Name" or null, "confidence": "high|medium|low"}},
  ...
]"""

DENORMALIZE_SYSTEM_PROMPT = """You are an expert at converting canonical solar equipment names to site-specific formats.

Different utility/permit sites have different naming conventions. Your task is to convert
a canonical equipment name to the format expected by a specific site.

Site-specific rules vary:
- Some sites use dropdown values that may be abbreviated
- Some sites want manufacturer and model in separate fields
- Some sites have specific formatting requirements

When uncertain, prefer the most common/recognizable format for that site.

Output ONLY the site-specific term as a plain string, no JSON or explanation."""

DENORMALIZE_USER_PROMPT_TEMPLATE = """Convert this canonical equipment term for site "{site_id}".

Canonical term: {canonical_term}

Known site conventions for {site_id}:
{site_conventions}

Return ONLY the site-specific term as plain text."""

# Site-specific naming conventions (extend as needed)
SITE_CONVENTIONS = {
    "sce": """
- SCE uses their own equipment lists
- Inverters: Usually full model number with manufacturer
- Modules: Manufacturer followed by model, power in parentheses
- Batteries: Full product name
""",
    "ladwp": """
- LADWP uses abbreviated formats
- Inverters: Manufacturer-Model format
- Modules: Model number only in some forms
""",
    "pge": """
- PG&E uses CEC-listed equipment names exactly
- Match CEC equipment list format when possible
""",
    "sdge": """
- SDG&E uses standard manufacturer + model format
- Similar to CEC listing format
""",
}


def get_site_conventions(site_id: str) -> str:
    """Get site-specific naming conventions, or generic guidance if unknown."""
    return SITE_CONVENTIONS.get(
        site_id.lower(),
        "No specific conventions known. Use the most standard/recognizable format.",
    )
