from collections.abc import Iterator

from fhir_sense.chart import Chart
from fhir_sense.fhir import name_of
from fhir_sense.findings import Match
from fhir_sense.labs import Comparison, compare_results
from fhir_sense.rules.registry import chart_rule

STEP = 1000
FIT = 3


@chart_rule("lab-unit-scale")
def check(chart: Chart) -> Iterator[Match]:
    for comparison in compare_results(chart.of("Observation")):
        value = comparison.result.value
        if any(_fits(comparison, value * factor) for factor in (STEP, 1 / STEP)):
            yield Match(
                records=(name_of(comparison.result.record),),
                message="The value fits this test only if the unit is off by a factor of 1,000.",
                details=comparison.details(),
                path="valueQuantity",
            )


def _fits(comparison: Comparison, corrected: float) -> bool:
    if usual := comparison.usual:
        return usual / FIT < corrected < usual * FIT
    result, analyte = comparison.result, comparison.result.analyte
    return bool(analyte and not analyte.is_possible(result.value) and analyte.is_common(corrected))
