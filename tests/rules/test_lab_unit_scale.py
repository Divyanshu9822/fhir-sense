from records import observation

RULE = "lab-unit-scale"


def test_flags_hemoglobin_in_milligrams(check):
    assert check(RULE, observation("718-7", 13.2, "mg/dL"))


def test_flags_an_unlisted_test_by_its_own_history(check):
    usual = [
        observation("99999-1", value, "mg/L", f"2020-0{i}-01")
        for i, value in enumerate((4, 5, 6), 1)
    ]
    assert len(check(RULE, *usual, observation("99999-1", 5, "g/L"))) == 1


def test_ignores_a_correct_conversion(check):
    usual = [
        observation("718-7", value, "g/dL", f"2020-0{i}-01")
        for i, value in enumerate((13, 14, 13.5), 1)
    ]
    assert not check(RULE, *usual, observation("718-7", 132, "g/L"))


def test_ignores_a_severe_result(check):
    assert not check(RULE, observation("2345-7", 1400, "mg/dL"))
