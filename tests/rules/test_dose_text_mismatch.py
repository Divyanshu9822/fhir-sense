import pytest

from records import dosage, order

RULE = "dose-text-mismatch"


@pytest.mark.parametrize(
    ("text", "value", "unit"),
    [
        ("Take 1 tablet by mouth once daily", 40, "{tbl}"),
        ("Take one capsule daily", 2, "{capsule}"),
        ("Give 500 mg twice a day", 5000, "mg"),
        ("5 mL every 6 hours", 50, "mL"),
        ("Take 1-2 tablets as needed", 3, "{tbl}"),
    ],
)
def test_flags_different_amounts(check, text, value, unit):
    assert check(RULE, order(dosageInstruction=dosage(text, value, unit)))


@pytest.mark.parametrize(
    ("text", "value", "unit"),
    [
        ("Take 1-2 tablets as needed", 2, "{tbl}"),
        ("Take 1/2 tablet daily", 0.5, "{tbl}"),
        ("Take half a tablet or one tablet", 1, "{tbl}"),
        ("Take 2 tablets (5 mg each)", 10, "mg"),
        ("Take 2 tablets", 10, "mg"),
        ("Use as directed", 40, "{tbl}"),
        ("Take 1 tablet on day 1, then 2 tablets daily", 2, "{tbl}"),
    ],
)
def test_ignores_amounts_that_agree_or_cannot_be_compared(check, text, value, unit):
    assert not check(RULE, order(dosageInstruction=dosage(text, value, unit)))
