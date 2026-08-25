"""Measurement units and conversion between metric and imperial systems.

A small, dependency-free unit model. Each known unit belongs to a *dimension*
(volume or mass), a *system* (metric or imperial) and carries a factor to a
canonical base unit (millilitres for volume, grams for mass). Conversions are
exact ratios of those factors. Unknown or count-based units (e.g. "clove") are
left untouched by callers.
"""

from __future__ import annotations

from dataclasses import dataclass

VOLUME = "volume"
MASS = "mass"
METRIC = "metric"
IMPERIAL = "imperial"


@dataclass(frozen=True)
class Unit:
    name: str
    dimension: str
    system: str
    to_base: float  # multiply a quantity in this unit to get the base unit


# Base units: millilitres (volume) and grams (mass).
_UNITS: dict[str, Unit] = {
    # Volume — metric
    "ml": Unit("ml", VOLUME, METRIC, 1.0),
    "l": Unit("l", VOLUME, METRIC, 1000.0),
    # Volume — imperial / US customary
    "tsp": Unit("tsp", VOLUME, IMPERIAL, 4.928922),
    "tbsp": Unit("tbsp", VOLUME, IMPERIAL, 14.786765),
    "fl_oz": Unit("fl_oz", VOLUME, IMPERIAL, 29.57353),
    "cup": Unit("cup", VOLUME, IMPERIAL, 236.5882),
    "pint": Unit("pint", VOLUME, IMPERIAL, 473.1765),
    "quart": Unit("quart", VOLUME, IMPERIAL, 946.3529),
    "gallon": Unit("gallon", VOLUME, IMPERIAL, 3785.412),
    # Mass — metric
    "mg": Unit("mg", MASS, METRIC, 0.001),
    "g": Unit("g", MASS, METRIC, 1.0),
    "kg": Unit("kg", MASS, METRIC, 1000.0),
    # Mass — imperial
    "oz": Unit("oz", MASS, IMPERIAL, 28.34952),
    "lb": Unit("lb", MASS, IMPERIAL, 453.5924),
}

# Common spellings mapped onto canonical unit keys.
_ALIASES: dict[str, str] = {
    "milliliter": "ml", "milliliters": "ml", "millilitre": "ml", "millilitres": "ml",
    "liter": "l", "liters": "l", "litre": "l", "litres": "l",
    "teaspoon": "tsp", "teaspoons": "tsp",
    "tablespoon": "tbsp", "tablespoons": "tbsp",
    "fluid ounce": "fl_oz", "fluid ounces": "fl_oz", "floz": "fl_oz",
    "cups": "cup",
    "pints": "pint", "quarts": "quart", "gallons": "gallon",
    "milligram": "mg", "milligrams": "mg",
    "gram": "g", "grams": "g", "gramme": "g", "grammes": "g",
    "kilogram": "kg", "kilograms": "kg", "kilo": "kg", "kilos": "kg",
    "ounce": "oz", "ounces": "oz",
    "pound": "lb", "pounds": "lb", "lbs": "lb",
}

# The canonical unit used when converting into a system.
_CANONICAL: dict[tuple[str, str], str] = {
    (VOLUME, METRIC): "ml",
    (VOLUME, IMPERIAL): "fl_oz",
    (MASS, METRIC): "g",
    (MASS, IMPERIAL): "oz",
}


def normalize_unit(unit: str | None) -> str | None:
    """Return the canonical key for a unit string, or ``None`` if unrecognised."""

    if not unit:
        return None
    key = unit.strip().lower()
    key = _ALIASES.get(key, key)
    return key if key in _UNITS else None


def is_convertible(unit: str | None) -> bool:
    return normalize_unit(unit) is not None


def convert(quantity: float, from_unit: str, to_unit: str) -> float:
    """Convert ``quantity`` from one unit to another within the same dimension."""

    src = normalize_unit(from_unit)
    dst = normalize_unit(to_unit)
    if src is None or dst is None:
        raise ValueError("Unknown unit in conversion.")
    src_unit, dst_unit = _UNITS[src], _UNITS[dst]
    if src_unit.dimension != dst_unit.dimension:
        raise ValueError("Cannot convert between different dimensions.")
    return quantity * src_unit.to_base / dst_unit.to_base


def to_system(quantity: float, unit: str, system: str) -> tuple[float, str]:
    """Convert a quantity to the canonical unit of ``system``.

    If the unit is unknown or already in the requested system's canonical form,
    it is returned unchanged.
    """

    key = normalize_unit(unit)
    if key is None:
        return quantity, unit
    source = _UNITS[key]
    target_name = _CANONICAL[(source.dimension, system)]
    return convert(quantity, key, target_name), target_name
