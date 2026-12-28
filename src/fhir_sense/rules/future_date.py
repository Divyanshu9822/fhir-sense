from collections.abc import Iterator
from datetime import timedelta

from fhir_sense.chart import Chart
from fhir_sense.dates import all_dates
from fhir_sense.fhir import name_of
from fhir_sense.findings import Match
from fhir_sense.rules.registry import chart_rule

ONE_DAY = timedelta(days=1)


@chart_rule("future-date")
def check(chart: Chart) -> Iterator[Match]:
    reported = set()
    for record, field, day in all_dates(chart):
        if day - chart.as_of > ONE_DAY and record["id"] not in reported:
            reported.add(record["id"])
            yield Match(
                records=(name_of(record),),
                message="The record describes something that has not happened yet.",
                details={"date": day.isoformat(), "checked as of": chart.as_of.isoformat()},
                path=field,
            )
