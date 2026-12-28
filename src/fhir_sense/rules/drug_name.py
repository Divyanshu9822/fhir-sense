from collections.abc import Iterator

from fhir_sense.chart import Chart
from fhir_sense.fhir import RXNORM, as_dict, as_text, codes_in, displays_in, name_of
from fhir_sense.findings import Match
from fhir_sense.knowledge.drugs import ingredients_in_text, ingredients_of_code
from fhir_sense.rules.registry import chart_rule


@chart_rule("drug-name-mismatch")
def check(chart: Chart) -> Iterator[Match]:
    for kind in ("MedicationRequest", "MedicationStatement"):
        for record in chart.of(kind):
            concept = as_dict(record.get("medicationCodeableConcept"))
            written = as_text(concept.get("text"))
            coded = _coded_ingredients(concept)
            named = ingredients_in_text(written)
            if coded and named and coded.isdisjoint(named):
                yield Match(
                    records=(name_of(record),),
                    message="The drug code and the drug text name different medicines.",
                    details={
                        "code": ", ".join(codes_in(concept, RXNORM)),
                        "code display": ", ".join(displays_in(concept)),
                        "text": written,
                    },
                    path="medicationCodeableConcept",
                )


def _coded_ingredients(concept: dict) -> frozenset[str]:
    """Falls back to the display name when RxNorm no longer lists the code."""
    known = [ingredients_of_code(code) for code in codes_in(concept, RXNORM)]
    return frozenset().union(*known) or frozenset().union(
        *(ingredients_in_text(display) for display in displays_in(concept))
    )
