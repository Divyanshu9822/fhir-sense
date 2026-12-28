import re
from collections import Counter
from collections.abc import Iterator

from fhir_sense.chart import Chart
from fhir_sense.fhir import LOINC, Record, as_dict, as_text, codes_in, day_of, displays_in, name_of
from fhir_sense.findings import Match
from fhir_sense.rules.registry import chart_rule

BLOOD_GROUP_TESTS = {"882-1", "883-9"}
FIRST_RELIABLE_AGE = 1
GROUP = re.compile(r"^(?:blood )?(?:group |type )?(?:abo )?(AB|A|B|O)(?![a-z])", re.IGNORECASE)
TRANSPLANT = re.compile(
    r"(?:marrow|stem cell|cord blood).*transplant|transplant.*(?:marrow|stem cell|cord blood)"
)


@chart_rule("blood-group-changed")
def check(chart: Chart) -> Iterator[Match]:
    groups = {
        name_of(result): group
        for result in chart.of("Observation")
        if BLOOD_GROUP_TESTS & set(codes_in(result.get("code"), LOINC))
        and _is_old_enough(chart, result)
        and (group := _group(result))
    }
    if len(set(groups.values())) < 2 or _had_transplant(chart):
        return
    counts = Counter(groups.values()).most_common()
    usual = counts[0][0] if counts[0][1] > counts[1][1] else None
    yield Match(
        records=tuple(name for name, group in groups.items() if group != usual),
        message="The blood group differs from the patient's other results.",
        details={"groups": ", ".join(sorted(set(groups.values())))},
        path="value",
    )


def _group(result: Record) -> str | None:
    concept = as_dict(result.get("valueCodeableConcept"))
    names = [as_text(result.get("valueString")), as_text(concept.get("text"))]
    for name in [*names, *displays_in(concept)]:
        if match := GROUP.match(name):
            return match[1].upper()
    return None


def _is_old_enough(chart: Chart, result: Record) -> bool:
    """Blood groups of babies are not fully formed, so early results can be unclear."""
    day = day_of(result.get("effectiveDateTime"))
    age = chart.age_on(day) if day else None
    return age is None or age >= FIRST_RELIABLE_AGE


def _had_transplant(chart: Chart) -> bool:
    for record in [*chart.of("Procedure"), *chart.of("Condition")]:
        concept = as_dict(record.get("code"))
        names = [as_text(concept.get("text")), *displays_in(concept)]
        if any(TRANSPLANT.search(name.casefold()) for name in names):
            return True
    return False
