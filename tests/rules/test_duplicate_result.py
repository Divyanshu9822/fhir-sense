from records import observation

RULE = "duplicate-result"


def sodium(**fields):
    return observation("2951-2", 140, "mmol/L") | fields


def test_flags_the_same_result_twice(check):
    (match,) = check(RULE, sodium(), sodium())
    assert len(match.records) == 2


def test_ignores_a_repeat_later_that_day(check):
    assert not check(RULE, sodium(), sodium(effectiveDateTime="2024-01-01T15:00:00-05:00"))


def test_ignores_a_corrected_result(check):
    assert not check(RULE, sodium(), sodium(status="corrected"))


def test_ignores_another_sample(check):
    assert not check(RULE, sodium(), sodium(specimen={"reference": "Specimen/2"}))


def test_ignores_results_without_a_time(check):
    dated = sodium(effectiveDateTime="2024-01-01")
    assert not check(RULE, dated, sodium(effectiveDateTime="2024-01-01"))
