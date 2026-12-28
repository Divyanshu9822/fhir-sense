from collections.abc import Iterator

from fhir_sense.chart import Chart
from fhir_sense.fhir import LOINC, as_dict, as_text, codes_in, displays_in, name_of
from fhir_sense.findings import Match
from fhir_sense.knowledge.lab_names import group_of
from fhir_sense.labs import analytes_by_code
from fhir_sense.rules.registry import chart_rule


@chart_rule("lab-name-mismatch")
def check(chart: Chart) -> Iterator[Match]:
    for result in chart.of("Observation"):
        concept = as_dict(result.get("code"))
        written = as_text(concept.get("text"))
        named, coded = group_of(written), _coded_groups(concept)
        if named and coded and named not in coded:
            yield Match(
                records=(name_of(result),),
                message="The lab code and the lab text name different tests.",
                details={
                    "code": ", ".join(codes_in(concept, LOINC)),
                    "code display": ", ".join(displays_in(concept)),
                    "text": written,
                },
                path="code",
            )


def _coded_groups(concept: dict) -> set[str]:
    known = [analytes_by_code().get(code) for code in codes_in(concept, LOINC)]
    names = [analyte.name for analyte in known if analyte] or displays_in(concept)
    return {group for name in names if (group := group_of(name))}
