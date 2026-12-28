import re
from collections.abc import Iterator

from fhir_sense.chart import Chart
from fhir_sense.fhir import Record, as_dict, as_dicts, as_text, codes_in, name_of
from fhir_sense.findings import Match
from fhir_sense.rules.registry import chart_rule

CATEGORY = "http://terminology.hl7.org/CodeSystem/observation-category"
FINISHED = {"final", "amended", "corrected"}
UNFINISHED = re.compile(
    r"\b(?:pending|to follow|awaiting|awaited|in progress|in process|tbd"
    r"|not yet (?:available|reported|resulted|done))\b"
)
LONGEST_PLACEHOLDER = 40


@chart_rule("final-without-result")
def check(chart: Chart) -> Iterator[Match]:
    for result in chart.of("Observation"):
        written = _text_value(result)
        if (
            as_text(result.get("status")) in FINISHED
            and len(written) <= LONGEST_PLACEHOLDER
            and UNFINISHED.search(written.casefold())
            and _is_lab(result)
        ):
            yield Match(
                records=(name_of(result),),
                message="The result is marked as finished, but its text says it is not.",
                details={"status": result["status"], "value": written},
                path="status",
            )


def _text_value(result: Record) -> str:
    concept = as_dict(result.get("valueCodeableConcept"))
    return as_text(result.get("valueString")) or as_text(concept.get("text"))


def _is_lab(result: Record) -> bool:
    categories = as_dicts(result.get("category"))
    return any("laboratory" in codes_in(category, CATEGORY) for category in categories)
