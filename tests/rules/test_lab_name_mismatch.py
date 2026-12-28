import pytest

from records import LOINC, observation

RULE = "lab-name-mismatch"


def result(code, text, display=None):
    coding = {"system": LOINC, "code": code} | ({"display": display} if display else {})
    return observation(code, 4, "mmol/L") | {"code": {"coding": [coding], "text": text}}


@pytest.mark.parametrize("text", ["Albumin [Mass/volume] in Serum or Plasma", "Na", "Hgb"])
def test_flags_another_test(check, text):
    assert check(RULE, result("2823-3", text))


def test_flags_by_display_when_the_code_is_not_listed(check):
    display = "Leukocytes [#/area] in Urine sediment by Microscopy"
    assert check(RULE, result("5821-4", "Creatinine", display))


@pytest.mark.parametrize("text", ["K+", "potassium, serum", "Potassium (POCT)", "Chem 7", ""])
def test_ignores_the_same_test_or_unknown_names(check, text):
    assert not check(RULE, result("2823-3", text))


def test_ignores_related_tests_and_ratios(check):
    assert not check(RULE, result("18262-6", "Cholesterol"))
    assert not check(RULE, result("1751-7", "Albumin/Creatinine ratio"))
    assert not check(RULE, result("4548-4", "Hemoglobin A1c", "Hemoglobin A1c in Blood"))
