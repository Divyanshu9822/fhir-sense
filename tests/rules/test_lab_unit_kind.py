import pytest

from records import observation

RULE = "lab-unit-kind"


def named(name, value, unit):
    result = observation("99999-9", value, unit)
    result["code"]["coding"][0]["display"] = name
    return result


@pytest.mark.parametrize(
    ("code", "unit"),
    [("2951-2", "g/dL"), ("17861-6", "mmol/L"), ("2075-0", "cm"), ("4544-3", "g/dL")],
)
def test_flags_listed_tests(check, code, unit):
    assert check(RULE, observation(code, 5, unit))


def test_flags_unlisted_tests_by_their_loinc_name(check):
    assert check(RULE, named("Ferritin [Mass/volume] in Serum or Plasma", 80, "mmol/L"))
    assert check(RULE, named("Lactate [Moles/volume] in Blood", 1.2, "mg/dL"))


@pytest.mark.parametrize("unit", ["mmol/L", "meq/L", "mEq/L", "umol/L", "mmol/l"])
def test_ignores_units_of_the_right_kind(check, unit):
    assert not check(RULE, observation("2951-2", 140, unit))


@pytest.mark.parametrize("unit", ["", "units", "mg%"])
def test_ignores_missing_and_unknown_units(check, unit):
    assert not check(RULE, observation("2951-2", 140, unit))


def test_ignores_names_from_other_code_systems(check):
    result = named("Ferritin [Mass/volume]", 80, "mmol/L")
    result["code"]["coding"][0]["system"] = "http://hospital.example"
    assert not check(RULE, result)
