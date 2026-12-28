import pytest

from records import observation

RULE = "lab-tenfold"


def history(code, unit, *values):
    return [observation(code, v, unit, f"202{i}-01-01") for i, v in enumerate(values)]


@pytest.mark.parametrize("value", [40.8, 0.41])
def test_flags_a_slip_against_history(check, value):
    usual = history("2823-3", "mmol/L", 4.1, 4.3, 3.9)
    (match,) = check(RULE, *usual, observation("2823-3", value, "mmol/L"))
    assert match.details["patient's usual"] == "4.1 mmol/L"


def test_flags_an_impossible_first_result(check):
    assert check(RULE, observation("2951-2", 14, "mmol/L"))


@pytest.mark.parametrize(
    ("code", "value", "unit"), [("2823-3", 7.9, "mmol/L"), ("2951-2", 104, "mmol/L")]
)
def test_ignores_severe_illness(check, code, value, unit):
    assert not check(RULE, observation(code, value, unit))


def test_ignores_tests_that_can_rise_tenfold(check):
    usual = history("1742-6", "U/L", 25, 30, 28)
    assert not check(RULE, *usual, observation("1742-6", 280, "U/L"))


def test_does_not_blame_the_other_results(check):
    usual = history("718-7", "g/dL", 13, 14, 13.5)
    slip = observation("718-7", 135, "g/dL")
    (match,) = check(RULE, *usual, slip)
    assert match.records == (f"Observation/{slip['id']}",)


def test_flags_a_history_with_the_same_mistake_throughout(check):
    sodium = [observation("2951-2", 14, "mmol/L", f"202{n}-01-01") for n in range(5)]
    assert len(check(RULE, *sodium)) == 5
