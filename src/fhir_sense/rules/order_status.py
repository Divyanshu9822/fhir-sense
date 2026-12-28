from collections import defaultdict
from collections.abc import Iterator

from fhir_sense.chart import Chart
from fhir_sense.fhir import (
    RXNORM,
    Record,
    as_text,
    code_in,
    day_of,
    link_target,
    name_of,
)
from fhir_sense.findings import Match
from fhir_sense.rules.registry import chart_rule

# "completed" is left out, because a finished supply is often reissued on the same day.
ENDED = {"stopped", "cancelled"}


@chart_rule("order-active-and-ended")
def check(chart: Chart) -> Iterator[Match]:
    same_order: dict[tuple, list[Record]] = defaultdict(list)
    for order in chart.of("MedicationRequest"):
        code = code_in(order.get("medicationCodeableConcept"), RXNORM)
        written = day_of(order.get("authoredOn"))
        if code and written and order.get("intent") == "order":
            same_order[code, written].append(order)
    for (code, written), orders in same_order.items():
        active = [o for o in orders if o.get("status") == "active"]
        ended = [
            o for o in orders if as_text(o.get("status")) in ENDED and not _replaced(o, active)
        ]
        if active and ended:
            statuses = sorted({as_text(order["status"]) for order in active + ended})
            yield Match(
                records=tuple(map(name_of, active + ended)),
                message="The same prescription is recorded as both active and ended.",
                details={
                    "code": code,
                    "written": written.isoformat(),
                    "statuses": ", ".join(statuses),
                },
                path="status",
            )


def _replaced(order: Record, active: list[Record]) -> bool:
    return any(link_target(newer.get("priorPrescription")) == order["id"] for newer in active)
