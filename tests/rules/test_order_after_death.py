from records import observation, order, patient

RULE = "order-after-death"
DECEASED = patient(deceasedDateTime="2023-05-01T10:00:00-05:00")


def test_flags_a_prescription_after_death(check):
    assert check(RULE, DECEASED, order(authoredOn="2024-01-01"))


def test_ignores_orders_before_or_on_the_day(check):
    assert not check(RULE, DECEASED, order(authoredOn="2023-05-02"))


def test_ignores_autopsy_results(check):
    assert not check(RULE, DECEASED, observation("69453-9", 1, "1", "2023-05-04"))
