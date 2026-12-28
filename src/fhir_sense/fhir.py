"""Reads single facts out of FHIR records. Anything malformed is treated as absent."""

from collections.abc import Iterator
from datetime import date, datetime
from functools import lru_cache
from typing import Any

Record = dict[str, Any]

LOINC = "http://loinc.org"
SNOMED = "http://snomed.info/sct"
RXNORM = "http://www.nlm.nih.gov/research/umls/rxnorm"
ICD10CM = "http://hl7.org/fhir/sid/icd-10-cm"
UCUM = "http://unitsofmeasure.org"
BIRTH_SEX = "http://hl7.org/fhir/us/core/StructureDefinition/us-core-birthsex"


def as_dict(value: Any) -> Record:
    return value if isinstance(value, dict) else {}


def as_dicts(value: Any) -> list[Record]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def as_text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def name_of(record: Record) -> str:
    return f"{record['resourceType']}/{record['id']}"


def link_target(value: Any) -> str | None:
    """The id at the end of a relative, absolute or urn:uuid reference."""
    reference = as_text(as_dict(value).get("reference")).split("/_history/")[0]
    return reference.replace(":", "/").rsplit("/", 1)[-1] or None


def patient_of(record: Record) -> str | None:
    if record.get("resourceType") == "Patient":
        return as_text(record.get("id")) or None
    return link_target(record.get("subject")) or link_target(record.get("patient"))


def codes_in(concept: Any, system: str) -> Iterator[str]:
    for coding in as_dicts(as_dict(concept).get("coding")):
        if coding.get("system") == system and (code := as_text(coding.get("code"))):
            yield code


def code_in(concept: Any, system: str) -> str | None:
    return next(codes_in(concept, system), None)


def displays_in(concept: Any) -> Iterator[str]:
    for coding in as_dicts(as_dict(concept).get("coding")):
        if display := as_text(coding.get("display")):
            yield display


def status_code(record: Record, field: str) -> str | None:
    """The code of a status that FHIR stores as a concept, such as clinicalStatus."""
    codings = as_dicts(as_dict(record.get(field)).get("coding"))
    return as_text(codings[0].get("code")) if codings else None


def is_retracted(record: Record) -> bool:
    withdrawn = {"entered-in-error", "refuted"}
    return (
        as_text(record.get("status")) in withdrawn
        or status_code(record, "verificationStatus") in withdrawn
    )


def quantity(value: Any) -> tuple[float, str] | None:
    """A number and its unit code. The unit is empty when the record gives none."""
    amount = as_dict(value).get("value")
    if isinstance(amount, bool) or not isinstance(amount, int | float):
        return None
    return float(amount), as_text(value.get("code")) or as_text(value.get("unit"))


def day_of(value: Any) -> date | None:
    """The calendar day as written, so a time zone never moves it."""
    return _day(as_text(value)[:10])


@lru_cache(maxsize=4096)
def _day(text: str) -> date | None:
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def instant_of(value: Any) -> datetime | None:
    try:
        moment = datetime.fromisoformat(as_text(value))
    except ValueError:
        return None
    return moment if moment.tzinfo else None


def birth_sex(patient: Record) -> str | None:
    for extension in as_dicts(patient.get("extension")):
        if extension.get("url") == BIRTH_SEX:
            return as_text(extension.get("valueCode")) or None
    return None
