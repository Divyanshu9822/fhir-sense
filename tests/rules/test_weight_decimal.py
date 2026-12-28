import pytest

from records import body, patient

RULE = "weight-decimal"
USUAL = [*body("2021-01-01", 95, 180), *body("2022-01-01", 96, 180)]


@pytest.mark.parametrize("weight", [9.56, 956])
def test_flags_a_misplaced_decimal_point(check, weight):
    assert check(RULE, patient(), *USUAL, *body("2023-01-01", weight, 180))


def test_ignores_large_weight_loss_over_years(check):
    later = [*body("2023-01-01", 78, 180), *body("2024-01-01", 65, 180)]
    assert not check(RULE, patient(), *USUAL, *later)
