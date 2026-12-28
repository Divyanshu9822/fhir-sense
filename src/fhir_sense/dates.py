from collections.abc import Iterator
from datetime import date

from fhir_sense.chart import Chart
from fhir_sense.fhir import Record, day_of

EVENT_DATES = {
    "Observation": ("effectiveDateTime", "issued"),
    "MedicationRequest": ("authoredOn",),
    "Condition": ("onsetDateTime", "abatementDateTime", "recordedDate"),
    "AllergyIntolerance": ("onsetDateTime", "recordedDate"),
}


def dated_events(chart: Chart) -> Iterator[tuple[Record, str, date]]:
    """The first usable date of every record in the chart, and the field it came from."""
    for kind, fields in EVENT_DATES.items():
        for record in chart.of(kind):
            for field in fields:
                if day := day_of(record.get(field)):
                    yield record, field, day
                    break


def all_dates(chart: Chart) -> Iterator[tuple[Record, str, date]]:
    for kind, fields in EVENT_DATES.items():
        for record in chart.of(kind):
            for field in fields:
                if day := day_of(record.get(field)):
                    yield record, field, day
