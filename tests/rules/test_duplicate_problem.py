from fhir_sense.rules.duplicate_problem import CATEGORY
from records import condition

RULE = "duplicate-problem"


def diabetes(category="problem-list-item", status="active", **fields):
    return condition("44054006") | {
        "category": [{"coding": [{"system": CATEGORY, "code": category}]}],
        "clinicalStatus": {"coding": [{"code": status}]},
        **fields,
    }


def test_flags_a_problem_listed_twice(check):
    assert check(RULE, diabetes(), diabetes())


def test_ignores_the_same_diagnosis_at_two_visits(check):
    assert not check(RULE, diabetes("encounter-diagnosis"), diabetes("encounter-diagnosis"))


def test_ignores_a_resolved_entry(check):
    assert not check(RULE, diabetes(), diabetes(status="resolved"))


def test_ignores_entries_with_a_body_site(check):
    assert not check(
        RULE, diabetes(bodySite=[{"text": "left"}]), diabetes(bodySite=[{"text": "right"}])
    )
