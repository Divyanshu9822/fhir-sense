import pytest

from fhir_sense.knowledge.units import conversion


@pytest.mark.parametrize(
    ("unit", "target", "factor"),
    [("g/L", "g/dL", 0.1), ("mg/dL", "g/dL", 0.001), ("ug/mL", "mg/L", 1), ("%", "%", 1)],
)
def test_converts_units_of_the_same_kind(unit, target, factor):
    assert conversion(unit, target) == pytest.approx(factor)


@pytest.mark.parametrize(("unit", "target"), [("mmol/L", "mg/dL"), ("", "g/L")])
def test_refuses_to_mix_kinds(unit, target):
    assert conversion(unit, target) is None
