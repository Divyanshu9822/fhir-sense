from collections.abc import Iterator

from fhir_sense.body import Slip
from fhir_sense.chart import Chart
from fhir_sense.findings import Match
from fhir_sense.rules.registry import chart_rule
from fhir_sense.rules.support import body_match


@chart_rule("bmi-mismatch")
def check(chart: Chart) -> Iterator[Match]:
    for visit in chart.body_visits:
        if visit.slip is Slip.BMI:
            yield body_match(
                visit,
                "The BMI does not follow from the height and weight.",
                "height",
                "weight",
                "bmi",
            )
