from collections.abc import Iterator

from fhir_sense.chart import Chart
from fhir_sense.fhir import LOINC, Record, as_dicts, codes_in, name_of, quantity
from fhir_sense.findings import Match
from fhir_sense.rules.registry import chart_rule

SYSTOLIC, DIASTOLIC = "8480-6", "8462-4"


@chart_rule("diastolic-above-systolic")
def check(chart: Chart) -> Iterator[Match]:
    for reading in chart.of("Observation"):
        upper, lower = _part(reading, SYSTOLIC), _part(reading, DIASTOLIC)
        if upper and lower and upper[1] == lower[1] and lower[0] > upper[0] > 0:
            yield Match(
                records=(name_of(reading),),
                message="The lower blood pressure number is higher than the upper one.",
                details={"systolic": f"{upper[0]:g}", "diastolic": f"{lower[0]:g}"},
                path="component",
            )


def _part(reading: Record, code: str) -> tuple[float, str] | None:
    for part in as_dicts(reading.get("component")):
        if code in codes_in(part.get("code"), LOINC):
            return quantity(part.get("valueQuantity"))
    return None
