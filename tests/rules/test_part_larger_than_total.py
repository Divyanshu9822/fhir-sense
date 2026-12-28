import pytest

from records import observation

RULE = "part-larger-than-total"


@pytest.mark.parametrize(
    ("total", "part"),
    [(("2093-3", 162), ("2085-9", 181)), (("1975-2", 0.8), ("1968-7", 1.3))],
)
def test_flags_a_part_above_its_total(check, total, part):
    assert check(RULE, observation(*total, "mg/dL"), observation(*part, "mg/dL"))


def test_converts_units_before_comparing(check):
    total = observation("2885-2", 7, "g/dL")
    assert not check(RULE, total, observation("1751-7", 42, "g/L"))
    assert check(RULE, total, observation("1751-7", 82, "g/L"))


def test_ignores_rounding_and_other_days(check):
    total = observation("1975-2", 1.0, "mg/dL")
    assert not check(RULE, total, observation("1968-7", 1.04, "mg/dL"))
    assert not check(RULE, total, observation("1968-7", 2.4, "mg/dL", "2023-10-01"))


def test_leaves_a_slipped_unit_to_its_own_rule(check):
    total = observation("2093-3", 170, "mg/dL")
    assert not check(RULE, total, observation("13457-7", 84, "g/dL"))
