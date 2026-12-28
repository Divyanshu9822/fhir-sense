from records import body, patient

RULE = "height-weight-swapped"


def test_flags_a_swap_against_history(check):
    usual = [*body("2021-01-01", 85, 168), *body("2022-01-01", 84, 168)]
    (match,) = check(RULE, patient(), *usual, *body("2023-01-01", 168, 85))
    assert len(match.records) == 2


def test_flags_a_single_swap_when_the_bmi_was_kept(check):
    assert check(RULE, patient(), *body("2023-01-01", 168, 85, 30.1))


def test_ignores_a_tall_heavy_patient(check):
    visits = [*body("2021-01-01", 170, 185), *body("2022-01-01", 172, 185)]
    assert not check(RULE, patient(), *visits, *body("2023-01-01", 175, 185))
