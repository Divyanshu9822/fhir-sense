from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta

from fhir_sense.chart import Chart
from fhir_sense.fhir import Record, as_dict, as_text, instant_of, link_target, name_of
from fhir_sense.findings import Match
from fhir_sense.rules.registry import chart_rule

INPATIENT = {"IMP", "ACUTE", "NONAC"}
LONGEST_HANDOVER = timedelta(days=1)


@dataclass(frozen=True)
class Stay:
    record: Record
    hospital: str
    start: datetime
    end: datetime


@chart_rule("overlapping-hospital-stays")
def check(chart: Chart) -> Iterator[Match]:
    stays = sorted(filter(None, map(_stay, chart.of("Encounter"))), key=lambda stay: stay.start)
    for position, first in enumerate(stays):
        for second in stays[position + 1 :]:
            if second.start >= first.end:
                break
            shared = min(first.end, second.end) - second.start
            if first.hospital != second.hospital and shared > LONGEST_HANDOVER:
                yield Match(
                    records=(name_of(first.record), name_of(second.record)),
                    message="The patient is in two hospitals at the same time.",
                    details={"days in both": f"{shared / timedelta(days=1):.1f}"},
                    path="period",
                )


def _stay(encounter: Record) -> Stay | None:
    period, provider = as_dict(encounter.get("period")), as_dict(encounter.get("serviceProvider"))
    start, end = instant_of(period.get("start")), instant_of(period.get("end"))
    hospital = link_target(provider) or as_text(provider.get("display"))
    if (
        as_text(as_dict(encounter.get("class")).get("code")) not in INPATIENT
        or as_text(encounter.get("status")) != "finished"
        or encounter.get("partOf")
        or not (start and end and hospital)
    ):
        return None
    return Stay(encounter, hospital, start, end)
