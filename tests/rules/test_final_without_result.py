import pytest

from fhir_sense.rules.unfinished_result import CATEGORY
from records import record

RULE = "final-without-result"


def lab(text, status="final", category="laboratory"):
    kind = [{"coding": [{"system": CATEGORY, "code": category}]}]
    return record("Observation", status=status, valueString=text, category=kind)


@pytest.mark.parametrize("text", ["Result to follow", "PENDING", "Not yet available"])
def test_flags_placeholders(check, text):
    assert check(RULE, lab(text))


@pytest.mark.parametrize("text", ["Negative", "Independing", "", "No growth after 5 days"])
def test_ignores_real_results(check, text):
    assert not check(RULE, lab(text))


def test_ignores_honest_status_long_notes_and_other_categories(check):
    assert not check(RULE, lab("Pending", status="registered"))
    assert not check(RULE, lab("Pending", category="survey"))
    assert not check(RULE, lab("E. coli found. Sensitivity to a second panel is pending."))
