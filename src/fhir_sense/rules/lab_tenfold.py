from collections.abc import Iterator

from fhir_sense.chart import Chart
from fhir_sense.fhir import name_of
from fhir_sense.findings import Match
from fhir_sense.labs import Comparison, compare_results
from fhir_sense.rules.registry import chart_rule

FIT = 0.35


@chart_rule("lab-tenfold")
def check(chart: Chart) -> Iterator[Match]:
    for comparison in compare_results(chart.of("Observation")):
        result = comparison.result
        if not result.analyte or not result.analyte.steady:
            continue
        for factor, direction in ((0.1, "high"), (10, "low")):
            if _fits(comparison, result.value * factor):
                yield Match(
                    records=(name_of(result.record),),
                    message=f"The result looks ten times too {direction}. "
                    "Check the decimal point and the unit.",
                    details=comparison.details(),
                    path="valueQuantity",
                )


def _fits(comparison: Comparison, corrected: float) -> bool:
    if usual := comparison.usual:
        return abs(corrected - usual) <= FIT * usual
    analyte = comparison.result.analyte
    return not analyte.is_possible(comparison.result.value) and analyte.is_common(corrected)
