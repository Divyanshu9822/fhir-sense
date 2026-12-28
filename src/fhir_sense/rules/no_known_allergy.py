from collections.abc import Iterator

from fhir_sense.chart import Chart
from fhir_sense.fhir import RXNORM, SNOMED, Record, codes_in, name_of, status_code
from fhir_sense.findings import Match
from fhir_sense.rules.registry import chart_rule

ANY = "any"
STATEMENTS = {
    "716186003": ANY,
    "409137002": "medication",
    "429625007": "food",
    "428607008": "environment",
}


@chart_rule("no-known-allergy-conflict")
def check(chart: Chart) -> Iterator[Match]:
    active = [
        entry
        for entry in chart.of("AllergyIntolerance")
        if status_code(entry, "clinicalStatus") in (None, "active")
    ]
    allergies = [entry for entry in active if not _denied(entry)]
    for statement in active:
        for denied in _denied(statement):
            conflicting = [a for a in allergies if denied == ANY or denied in _kinds(a)]
            if conflicting:
                yield Match(
                    records=(name_of(statement), *map(name_of, conflicting)),
                    message="The chart says there is no known allergy, but also lists one.",
                    details={"statement covers": denied},
                    path="code",
                )


def _denied(entry: Record) -> set[str]:
    return {STATEMENTS[c] for c in codes_in(entry.get("code"), SNOMED) if c in STATEMENTS}


def _kinds(entry: Record) -> set[str]:
    listed = entry.get("category")
    kinds = (
        {kind for kind in listed if isinstance(kind, str)} if isinstance(listed, list) else set()
    )
    if any(codes_in(entry.get("code"), RXNORM)):
        kinds.add("medication")
    return kinds
