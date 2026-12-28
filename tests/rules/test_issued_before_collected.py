from records import observation

RULE = "issued-before-collected"


def test_flags_a_result_issued_a_year_early(check):
    assert check(RULE, observation("718-7", 13, "g/dL") | {"issued": "2023-01-01T09:00:00Z"})


def test_ignores_a_late_report_and_time_zones(check):
    for issued in ("2024-02-13T09:00:00Z", "2023-12-31T23:30:00-05:00"):
        assert not check(RULE, observation("718-7", 13, "g/dL") | {"issued": issued})
