from collections.abc import Iterator
from datetime import timedelta

from fhir_sense.chart import Chart
from fhir_sense.fhir import as_text, day_of, name_of
from fhir_sense.findings import Match
from fhir_sense.rules.registry import chart_rule

ONE_DAY = timedelta(days=1)


@chart_rule("order-after-death")
def check(chart: Chart) -> Iterator[Match]:
    died = day_of((chart.patient or {}).get("deceasedDateTime"))
    if not died:
        return
    for order in chart.of("MedicationRequest"):
        written = day_of(order.get("authoredOn"))
        if written and written - died > ONE_DAY and as_text(order.get("status")) != "cancelled":
            yield Match(
                records=(name_of(order),),
                message="The prescription was written after the patient died.",
                details={"written": written.isoformat(), "died": died.isoformat()},
                path="authoredOn",
            )
