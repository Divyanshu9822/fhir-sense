from records import order

RULE = "order-active-and-ended"


def test_flags_one_order_with_two_statuses(check):
    (match,) = check(RULE, order(), order(status="stopped"))
    assert len(match.records) == 2


def test_ignores_a_change_of_strength(check):
    assert not check(RULE, order("197361", status="stopped"), order("308135"))


def test_ignores_a_renewal_on_another_day(check):
    assert not check(RULE, order(status="stopped"), order(authoredOn="2024-06-01"))


def test_ignores_an_order_that_names_the_one_it_replaces(check):
    old = order(status="stopped")
    new = order(priorPrescription={"reference": f"MedicationRequest/{old['id']}"})
    assert not check(RULE, old, new)


def test_ignores_a_finished_supply_reissued_the_same_day(check):
    assert not check(RULE, order(), order(status="completed"))
