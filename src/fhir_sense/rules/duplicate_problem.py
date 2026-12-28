from collections import defaultdict
from collections.abc import Iterator

from fhir_sense.chart import Chart
from fhir_sense.fhir import (
    ICD10CM,
    SNOMED,
    Record,
    as_dicts,
    code_in,
    codes_in,
    name_of,
    status_code,
)
from fhir_sense.findings import Match
from fhir_sense.rules.registry import chart_rule

CATEGORY = "http://terminology.hl7.org/CodeSystem/condition-category"
ACTIVE = {"active", "recurrence", "relapse"}


@chart_rule("duplicate-problem")
def check(chart: Chart) -> Iterator[Match]:
    entries: dict[str, list[Record]] = defaultdict(list)
    for condition in chart.of("Condition"):
        concept = condition.get("code")
        code = code_in(concept, SNOMED) or code_in(concept, ICD10CM)
        if code and _is_on_problem_list(condition):
            entries[code].append(condition)
    for code, conditions in entries.items():
        if len(conditions) > 1:
            yield Match(
                records=tuple(map(name_of, conditions)),
                message="The same active problem is on the problem list more than once.",
                details={"code": code},
                path="code",
            )


def _is_on_problem_list(condition: Record) -> bool:
    categories = as_dicts(condition.get("category"))
    listed = any("problem-list-item" in codes_in(item, CATEGORY) for item in categories)
    return (
        listed
        and status_code(condition, "clinicalStatus") in ACTIVE
        and not condition.get("bodySite")
        and "abatementDateTime" not in condition
    )
