from records import ICD10CM, condition, patient

RULE = "condition-sex-conflict"
PREGNANCY, PROSTATE = "77386006", "266569009"


def test_flags_conditions_of_the_other_sex(check):
    assert check(RULE, patient(sex="M"), condition(PREGNANCY))
    assert check(RULE, patient(sex="F"), condition(PROSTATE))
    assert check(RULE, patient(sex="M"), condition("O80", ICD10CM))


def test_ignores_a_pregnant_transgender_man(check):
    assert not check(RULE, patient(sex="F", gender="male"), condition(PREGNANCY))


def test_ignores_patients_without_a_birth_sex(check):
    assert not check(RULE, patient(sex=None, gender="male"), condition(PREGNANCY))


def test_ignores_breast_cancer_in_men(check):
    assert not check(RULE, patient(sex="M"), condition("C50.9", ICD10CM))
