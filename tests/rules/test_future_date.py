from records import dosage, observation, order

RULE = "future-date"


def test_flags_a_result_from_the_future(check):
    (match,) = check(RULE, observation("718-7", 13, "g/dL", "2099-01-01"))
    assert match.details["checked as of"] == "2026-12-01"


def test_ignores_tomorrow_for_the_sake_of_time_zones(check):
    assert not check(RULE, observation("718-7", 13, "g/dL", "2026-12-02"))


def test_ignores_a_planned_start(check):
    planned = dosage("Once a year", 1, "{tbl}")
    planned[0]["timing"] = {"repeat": {"boundsPeriod": {"start": "2027-04-01"}}}
    assert not check(RULE, order(dosageInstruction=planned))
