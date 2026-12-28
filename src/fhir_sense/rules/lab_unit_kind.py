from collections.abc import Iterator

from fhir_sense.chart import Chart
from fhir_sense.fhir import LOINC, Record, as_dict, as_dicts, as_text, codes_in, name_of, quantity
from fhir_sense.findings import Match
from fhir_sense.knowledge.units import kind_of
from fhir_sense.labs import analytes_by_code
from fhir_sense.rules.registry import chart_rule

# LOINC names say what a test measures, in brackets after the substance.
KINDS_IN_NAMES = {
    "[Mass/volume]": "mass per volume",
    "[Moles/volume]": "amount per volume",
    "[Enzymatic activity/volume]": "activity per volume",
    "[Mass Fraction]": "share",
    "[Volume Fraction]": "share",
}


@chart_rule("lab-unit-kind")
def check(chart: Chart) -> Iterator[Match]:
    for result in chart.of("Observation"):
        measured = quantity(result.get("valueQuantity"))
        if not measured:
            continue
        value, unit = measured
        expected, found = _expected_kind(result), kind_of(unit)
        if expected and found and expected != found:
            yield Match(
                records=(name_of(result),),
                message="The unit cannot belong to this test. "
                "The unit, the value or the code is wrong.",
                details={
                    "recorded": f"{value:g} {unit}",
                    "unit measures": found,
                    "test measures": expected,
                },
                path="valueQuantity",
            )


def _expected_kind(result: Record) -> str | None:
    concept = as_dict(result.get("code"))
    for code in codes_in(concept, LOINC):
        if analyte := analytes_by_code().get(code):
            return kind_of(analyte.unit)
    for coding in as_dicts(concept.get("coding")):
        if coding.get("system") == LOINC:
            name = as_text(coding.get("display"))
            return next((kind for part, kind in KINDS_IN_NAMES.items() if part in name), None)
    return None
