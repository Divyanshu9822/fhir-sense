import re
from collections.abc import Iterator
from datetime import timedelta

from fhir_sense.chart import Chart
from fhir_sense.dates import dated_events
from fhir_sense.fhir import Record, as_dict, as_text, displays_in, name_of
from fhir_sense.findings import Match
from fhir_sense.rules.registry import chart_rule

ONE_DAY = timedelta(days=1)
LONGEST_PREGNANCY = timedelta(days=310)
PRENATAL = re.compile(r"\b(?:fetal|fetus|foetal|foetus|prenatal|antenatal|gestation\w*|amniotic)\b")


@chart_rule("event-before-birth")
def check(chart: Chart) -> Iterator[Match]:
    if not chart.birth_date:
        return
    for record, field, day in dated_events(chart):
        early = chart.birth_date - day
        if early > LONGEST_PREGNANCY or (early > ONE_DAY and not _may_be_prenatal(record)):
            yield Match(
                records=(name_of(record),),
                message="The record is dated before the patient was born.",
                details={"date": day.isoformat(), "born": chart.birth_date.isoformat()},
                path=field,
            )


def _may_be_prenatal(record: Record) -> bool:
    """A baby's chart can hold scans and diagnoses from the pregnancy."""
    if record["resourceType"] == "Condition":
        return True
    concept = as_dict(record.get("code"))
    names = " ".join([as_text(concept.get("text")), *displays_in(concept)])
    return bool(PRENATAL.search(names.casefold()))
