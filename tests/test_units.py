import math

import pytest

from app.core import units


def test_normalize_aliases():
    assert units.normalize_unit("Grams") == "g"
    assert units.normalize_unit(" teaspoon ") == "tsp"
    assert units.normalize_unit("clove") is None
    assert units.normalize_unit(None) is None


def test_convert_within_metric():
    assert math.isclose(units.convert(2, "l", "ml"), 2000.0)
    assert math.isclose(units.convert(500, "g", "kg"), 0.5)


def test_convert_metric_imperial_roundtrip():
    grams = units.convert(1, "lb", "g")
    assert math.isclose(grams, 453.5924, rel_tol=1e-4)
    back = units.convert(grams, "g", "lb")
    assert math.isclose(back, 1.0, rel_tol=1e-6)


def test_convert_rejects_cross_dimension():
    with pytest.raises(ValueError):
        units.convert(1, "g", "ml")


def test_convert_rejects_unknown():
    with pytest.raises(ValueError):
        units.convert(1, "pinch", "g")


def test_to_system_mass():
    qty, unit = units.to_system(1, "kg", units.IMPERIAL)
    assert unit == "oz"
    assert math.isclose(qty, 35.27396, rel_tol=1e-4)


def test_to_system_leaves_unknown_untouched():
    qty, unit = units.to_system(2, "clove", units.METRIC)
    assert (qty, unit) == (2, "clove")
