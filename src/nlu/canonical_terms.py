"""Seed data for canonical equipment terms.

This module provides the reference data for equipment normalization.
Each entry includes canonical name, manufacturer, model details, and common aliases.
"""

from typing import TypedDict


class EquipmentTerm(TypedDict, total=False):
    canonical: str
    manufacturer: str
    model: str
    model_number: str | None
    power_kw: float | None
    capacity_kwh: float | None
    category: str
    aliases: list[str]


# Inverters - String and Hybrid
INVERTERS: list[EquipmentTerm] = [
    # Tesla
    {
        "canonical": "Tesla Powerwall 3",
        "manufacturer": "Tesla",
        "model": "Powerwall 3",
        "model_number": "PW3",
        "power_kw": 11.5,
        "capacity_kwh": 13.5,
        "category": "inverter",
        "aliases": [
            "Powerwall 3",
            "PW3",
            "Tesla PW3",
            "Powerwall3",
            "Tesla Powerwall III",
        ],
    },
    {
        "canonical": "Tesla Powerwall 2",
        "manufacturer": "Tesla",
        "model": "Powerwall 2",
        "model_number": "PW2",
        "power_kw": 5.0,
        "capacity_kwh": 13.5,
        "category": "inverter",
        "aliases": ["Powerwall 2", "PW2", "Tesla PW2", "Powerwall2"],
    },
    # SolarEdge
    {
        "canonical": "SolarEdge SE7600H-US",
        "manufacturer": "SolarEdge",
        "model": "SE7600H-US",
        "model_number": "SE7600H-US",
        "power_kw": 7.6,
        "category": "inverter",
        "aliases": ["SE7600H", "SolarEdge 7600", "SE7600H-US000BNU4"],
    },
    {
        "canonical": "SolarEdge SE10000H-US",
        "manufacturer": "SolarEdge",
        "model": "SE10000H-US",
        "model_number": "SE10000H-US",
        "power_kw": 10.0,
        "category": "inverter",
        "aliases": ["SE10000H", "SolarEdge 10000", "SE10000H-US000BNU4"],
    },
    {
        "canonical": "SolarEdge SE11400H-US",
        "manufacturer": "SolarEdge",
        "model": "SE11400H-US",
        "model_number": "SE11400H-US",
        "power_kw": 11.4,
        "category": "inverter",
        "aliases": ["SE11400H", "SolarEdge 11400"],
    },
    # Enphase Microinverters
    {
        "canonical": "Enphase IQ8+",
        "manufacturer": "Enphase",
        "model": "IQ8+",
        "model_number": "IQ8PLUS-72-2-US",
        "power_kw": 0.29,
        "category": "inverter",
        "aliases": ["IQ8+", "IQ8 Plus", "Enphase IQ8 Plus", "IQ8PLUS"],
    },
    {
        "canonical": "Enphase IQ8M",
        "manufacturer": "Enphase",
        "model": "IQ8M",
        "model_number": "IQ8M-72-2-US",
        "power_kw": 0.33,
        "category": "inverter",
        "aliases": ["IQ8M", "IQ8-M", "Enphase IQ8-M"],
    },
    {
        "canonical": "Enphase IQ8A",
        "manufacturer": "Enphase",
        "model": "IQ8A",
        "model_number": "IQ8A-72-2-US",
        "power_kw": 0.366,
        "category": "inverter",
        "aliases": ["IQ8A", "IQ8-A", "Enphase IQ8-A"],
    },
    {
        "canonical": "Enphase IQ8H",
        "manufacturer": "Enphase",
        "model": "IQ8H",
        "model_number": "IQ8H-72-2-US",
        "power_kw": 0.384,
        "category": "inverter",
        "aliases": ["IQ8H", "IQ8-H", "Enphase IQ8-H"],
    },
    # Other Inverters
    {
        "canonical": "SMA Sunny Boy 7.7-US",
        "manufacturer": "SMA",
        "model": "Sunny Boy 7.7-US",
        "model_number": "SB7.7-1SP-US-41",
        "power_kw": 7.7,
        "category": "inverter",
        "aliases": ["SB7.7", "Sunny Boy 7.7", "SMA SB7.7"],
    },
]

# Solar Modules/Panels
MODULES: list[EquipmentTerm] = [
    # QCells
    {
        "canonical": "QCells Q.TRON BLK M-G2+ 430",
        "manufacturer": "QCells",
        "model": "Q.TRON BLK M-G2+",
        "model_number": "Q.TRON-G2+-430",
        "power_kw": 0.43,
        "category": "module",
        "aliases": [
            "Q.TRON 430",
            "QCells 430",
            "Q.TRON BLK M-G2+ 430W",
            "QCells Q.TRON 430",
        ],
    },
    {
        "canonical": "QCells Q.PEAK DUO BLK ML-G10+ 400",
        "manufacturer": "QCells",
        "model": "Q.PEAK DUO BLK ML-G10+",
        "model_number": "Q.PEAK-G10+-400",
        "power_kw": 0.4,
        "category": "module",
        "aliases": ["Q.PEAK 400", "QCells 400", "Q.PEAK DUO 400"],
    },
    # REC
    {
        "canonical": "REC Alpha Pure-RX 430",
        "manufacturer": "REC",
        "model": "Alpha Pure-RX",
        "model_number": "REC430AA-Pure-RX",
        "power_kw": 0.43,
        "category": "module",
        "aliases": ["REC 430", "Alpha Pure 430", "REC Alpha 430"],
    },
    {
        "canonical": "REC Alpha Pure 405",
        "manufacturer": "REC",
        "model": "Alpha Pure",
        "model_number": "REC405AA-Pure",
        "power_kw": 0.405,
        "category": "module",
        "aliases": ["REC 405", "Alpha Pure 405", "REC Alpha Pure"],
    },
    # LONGi
    {
        "canonical": "LONGi Hi-MO 6 Explorer 580",
        "manufacturer": "LONGi",
        "model": "Hi-MO 6 Explorer",
        "model_number": "LR5-72HTH-580M",
        "power_kw": 0.58,
        "category": "module",
        "aliases": ["LONGi 580", "Hi-MO 6 580", "LONGi Hi-MO 580"],
    },
    {
        "canonical": "LONGi Hi-MO 5 545",
        "manufacturer": "LONGi",
        "model": "Hi-MO 5",
        "model_number": "LR5-72HBD-545M",
        "power_kw": 0.545,
        "category": "module",
        "aliases": ["LONGi 545", "Hi-MO 5 545"],
    },
    # Canadian Solar
    {
        "canonical": "Canadian Solar BiHiKu7 CS7L-600MS",
        "manufacturer": "Canadian Solar",
        "model": "BiHiKu7",
        "model_number": "CS7L-600MS",
        "power_kw": 0.6,
        "category": "module",
        "aliases": ["CS BiHiKu 600", "Canadian Solar 600", "BiHiKu7 600"],
    },
    # Silfab
    {
        "canonical": "Silfab SIL-410 BG",
        "manufacturer": "Silfab",
        "model": "SIL-410 BG",
        "model_number": "SIL-410-BG",
        "power_kw": 0.41,
        "category": "module",
        "aliases": ["Silfab 410", "SIL-410", "Silfab SIL410"],
    },
]

# Batteries (standalone ESS)
BATTERIES: list[EquipmentTerm] = [
    # Tesla
    {
        "canonical": "Tesla Powerwall 3 Battery",
        "manufacturer": "Tesla",
        "model": "Powerwall 3",
        "model_number": "PW3-BAT",
        "capacity_kwh": 13.5,
        "category": "battery",
        "aliases": ["Powerwall 3 Battery", "PW3 Battery"],
    },
    # Enphase
    {
        "canonical": "Enphase IQ Battery 5P",
        "manufacturer": "Enphase",
        "model": "IQ Battery 5P",
        "model_number": "B03-T01-US00-1-3",
        "capacity_kwh": 5.0,
        "category": "battery",
        "aliases": ["IQ Battery 5P", "Enphase 5P", "IQ5P"],
    },
    {
        "canonical": "Enphase IQ Battery 10T",
        "manufacturer": "Enphase",
        "model": "IQ Battery 10T",
        "model_number": "B03-T02-US00-1-3",
        "capacity_kwh": 10.5,
        "category": "battery",
        "aliases": ["IQ Battery 10T", "Enphase 10T", "IQ10T"],
    },
    # FranklinWH
    {
        "canonical": "FranklinWH aPower",
        "manufacturer": "FranklinWH",
        "model": "aPower",
        "model_number": "FWH-AP",
        "capacity_kwh": 13.6,
        "category": "battery",
        "aliases": ["Franklin aPower", "FranklinWH Battery", "Franklin WH aPower"],
    },
    # LG
    {
        "canonical": "LG RESU16H Prime",
        "manufacturer": "LG",
        "model": "RESU16H Prime",
        "model_number": "RESU16H-R",
        "capacity_kwh": 16.0,
        "category": "battery",
        "aliases": ["RESU16H", "LG RESU 16H", "LG 16H Prime"],
    },
]

# Combined lookup for all equipment
ALL_EQUIPMENT: list[EquipmentTerm] = INVERTERS + MODULES + BATTERIES


def get_equipment_by_category(category: str) -> list[EquipmentTerm]:
    """Get all equipment terms for a specific category."""
    return [e for e in ALL_EQUIPMENT if e.get("category") == category.lower()]


def find_by_alias(alias: str) -> EquipmentTerm | None:
    """Find equipment by alias (case-insensitive)."""
    alias_lower = alias.lower().strip()
    for equipment in ALL_EQUIPMENT:
        if equipment["canonical"].lower() == alias_lower:
            return equipment
        for a in equipment.get("aliases", []):
            if a.lower() == alias_lower:
                return equipment
    return None


def get_all_canonical_names() -> list[str]:
    """Get list of all canonical equipment names."""
    return [e["canonical"] for e in ALL_EQUIPMENT]


def get_canonical_names_formatted() -> str:
    """Get formatted string of canonical names for use in prompts."""
    by_category: dict[str, list[str]] = {}
    for e in ALL_EQUIPMENT:
        cat = e.get("category", "other")
        if cat not in by_category:
            by_category[cat] = []
        by_category[cat].append(e["canonical"])

    lines = []
    for cat, names in sorted(by_category.items()):
        lines.append(f"\n{cat.upper()}S:")
        for name in sorted(names):
            lines.append(f"  - {name}")
    return "\n".join(lines)
