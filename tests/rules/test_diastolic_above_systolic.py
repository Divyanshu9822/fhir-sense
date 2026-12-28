from records import LOINC, record

RULE = "diastolic-above-systolic"


def reading(**values):
    codes = {"systolic": "8480-6", "diastolic": "8462-4"}
    parts = [
        {
            "code": {"coding": [{"system": LOINC, "code": codes[name]}]},
            "valueQuantity": {"value": value, "code": "mm[Hg]"},
        }
        for name, value in values.items()
    ]
    return record("Observation", status="final", component=parts)


def test_flags_swapped_numbers(check):
    assert check(RULE, reading(systolic=78, diastolic=124))


def test_ignores_the_order_of_the_parts(check):
    assert not check(RULE, reading(diastolic=78, systolic=124))


def test_ignores_equal_or_missing_numbers(check):
    assert not check(RULE, reading(systolic=80, diastolic=80))
    assert not check(RULE, reading(diastolic=80))
