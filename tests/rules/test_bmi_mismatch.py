from records import body, patient

RULE = "bmi-mismatch"


def test_flags_a_bmi_that_does_not_follow(check):
    assert check(RULE, patient(), *body("2024-01-01", 102.5, 184.5, 20.8))


def test_ignores_a_rounded_bmi(check):
    assert not check(RULE, patient(), *body("2024-01-01", 81.8, 170, 28))


def test_ignores_what_a_more_specific_rule_explains(check):
    assert not check(RULE, patient(), *body("2024-01-01", 154.3, 170, 24.2))
