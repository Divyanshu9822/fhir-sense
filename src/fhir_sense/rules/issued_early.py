from collections.abc import Iterator
from datetime import timedelta

from fhir_sense.chart import Chart
from fhir_sense.fhir import as_dict, day_of, name_of
from fhir_sense.findings import Match
from fhir_sense.rules.registry import chart_rule

CLOCK_DIFFERENCE = timedelta(days=1)


@chart_rule("issued-before-collected")
def check(chart: Chart) -> Iterator[Match]:
    for result in chart.of("Observation"):
        period = as_dict(result.get("effectivePeriod"))
        taken = day_of(result.get("effectiveDateTime")) or day_of(period.get("start"))
        issued = day_of(result.get("issued"))
        if taken and issued and taken - issued > CLOCK_DIFFERENCE:
            yield Match(
                records=(name_of(result),),
                message="The result was issued before the sample was taken.",
                details={"taken": taken.isoformat(), "issued": issued.isoformat()},
                path="issued",
            )
