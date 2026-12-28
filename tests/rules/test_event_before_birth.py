from records import condition, observation, order, patient

RULE = "event-before-birth"
CHILD = patient("2020-06-01")


def test_flags_results_and_orders_before_birth(check):
    assert check(RULE, CHILD, observation("2823-3", 4, "mmol/L", "2017-01-01"))
    assert check(RULE, CHILD, order(authoredOn="2020-03-01"))


def test_ignores_a_prenatal_scan(check):
    scan = observation("11727-5", 320, "g", "2020-02-01")
    scan["code"]["text"] = "Fetal body weight by ultrasound"
    assert not check(RULE, CHILD, scan)


def test_ignores_a_condition_diagnosed_in_the_womb(check):
    assert not check(RULE, CHILD, condition("13213009") | {"onsetDateTime": "2020-02-01"})


def test_ignores_patients_with_only_a_birth_year(check):
    result = observation("2823-3", 4, "mmol/L", "2017-01-01")
    assert not check(RULE, patient("2020"), result)
