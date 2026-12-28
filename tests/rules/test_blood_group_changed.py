import pytest

from records import LOINC, patient, record

RULE = "blood-group-changed"


def blood(group, day="2024-01-01", **fields):
    code = {"coding": [{"system": LOINC, "code": "882-1"}]}
    value = fields or {"valueCodeableConcept": {"text": group}}
    return record("Observation", status="final", code=code, effectiveDateTime=day, **value)


@pytest.mark.parametrize(
    ("first", "second"),
    [("Blood group A Rh(D) positive", "Blood group O Rh(D) positive"), ("AB Pos", "B Pos")],
)
def test_flags_another_group(check, first, second):
    assert check(RULE, patient(), blood(first), blood(second))


def test_names_only_the_odd_one_out(check):
    odd = blood("O positive")
    (match,) = check(RULE, patient(), blood("A positive"), blood("A+"), odd)
    assert match.records == (f"Observation/{odd['id']}",)


@pytest.mark.parametrize("second", ["A+", "Group A", "A Rh negative", "See note", "Unknown"])
def test_ignores_other_ways_to_write_it(check, second):
    assert not check(RULE, patient(), blood("Blood group A Rh(D) positive"), blood(second))


def test_ignores_transplants_and_babies(check):
    transplant = record("Procedure", code={"text": "Allogeneic stem cell transplantation"})
    assert not check(RULE, patient(), transplant, blood("A positive"), blood("O positive"))
    baby = patient("2023-12-01")
    assert not check(RULE, baby, blood("O positive"), blood("A positive", "2026-01-01"))
