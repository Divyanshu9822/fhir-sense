from records import record

RULE = "overlapping-hospital-stays"


def stay(hospital, start, end, kind="IMP", **fields):
    period = {"start": f"2024-05-{start}:00:00-05:00", "end": f"2024-05-{end}:00:00-05:00"}
    provider = {"display": hospital}
    fields = {"class": {"code": kind}, "status": "finished"} | fields
    return record("Encounter", period=period, serviceProvider=provider, **fields)


FIRST = stay("North", "03T10", "12T10")


def test_flags_two_hospitals_at_once(check):
    (match,) = check(RULE, FIRST, stay("South", "06T10", "15T10"))
    assert match.details == {"days in both": "6.0"}


def test_flags_a_stay_inside_another(check):
    assert check(RULE, stay("South", "06T10", "08T10"), FIRST)


def test_ignores_a_transfer(check):
    assert not check(RULE, FIRST, stay("South", "12T08", "15T10"))


def test_ignores_wards_visits_and_linked_stays(check):
    assert not check(RULE, FIRST, stay("North", "06T10", "15T10"))
    assert not check(RULE, FIRST, stay("South", "06T10", "15T10", kind="AMB"))
    part = {"reference": "Encounter/1"}
    assert not check(RULE, FIRST, stay("South", "06T10", "15T10", partOf=part))
