from collections.abc import Iterator

from fhir_sense.body import Slip
from fhir_sense.chart import Chart
from fhir_sense.findings import Match
from fhir_sense.rules.registry import chart_rule
from fhir_sense.rules.support import body_match


@chart_rule("adult-height-jump")
def check(chart: Chart) -> Iterator[Match]:
    for visit in chart.body_visits:
        if visit.slip is Slip.HEIGHT:
            message = "The height is more than 20 cm away from this adult's other visits."
            yield body_match(visit, message, "height")
