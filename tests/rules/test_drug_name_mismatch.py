import pytest

from records import order

RULE = "drug-name-mismatch"


@pytest.mark.parametrize("text", ["warfarin 5 mg", "Jantoven 5 mg tablet", "METFORMIN HCL 500 MG"])
def test_flags_another_medicine(check, text):
    assert check(RULE, order("197361", text))


@pytest.mark.parametrize(
    "text",
    [
        "amlodipine besylate 5 mg",
        "Norvasc 5 mg",
        "blood pressure tablet",
        "",
    ],
)
def test_ignores_the_same_medicine_or_unknown_words(check, text):
    assert not check(RULE, order("197361", text))


def test_ignores_a_combination_that_contains_the_drug(check):
    assert not check(RULE, order("197361", "amlodipine / benazepril 5-10 mg"))


def test_flags_by_display_when_rxnorm_no_longer_lists_the_code(check):
    retired = order("999999999", "Lasix 40 mg", display="lisinopril 10 MG Oral Tablet")
    assert check(RULE, retired)
