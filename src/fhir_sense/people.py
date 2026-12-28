from dataclasses import dataclass

from fhir_sense.fhir import Record, as_dicts, as_text, name_of


@dataclass(frozen=True)
class Person:
    """The few facts needed to notice that two registrations are the same person."""

    record: str
    name: tuple[str, ...]
    birth_date: str
    contacts: frozenset[str]


def person_from(patient: Record) -> Person | None:
    names = as_dicts(patient.get("name"))
    official = next((n for n in names if n.get("use") == "official"), names[0] if names else {})
    given = official.get("given")
    parts = [official.get("family"), *(given if isinstance(given, list) else [])]
    name = tuple(as_text(part).casefold() for part in parts if as_text(part))
    birth_date = as_text(patient.get("birthDate"))
    if len(name) < 2 or len(birth_date) < 10:
        return None
    return Person(name_of(patient), name, birth_date, frozenset(_contacts(patient)))


def _contacts(patient: Record):
    for address in as_dicts(patient.get("address")):
        lines = address.get("line")
        street = " ".join(as_text(line) for line in lines) if isinstance(lines, list) else ""
        if street.strip():
            yield f"{street} {as_text(address.get('postalCode'))}".casefold()
    for telecom in as_dicts(patient.get("telecom")):
        if value := as_text(telecom.get("value")):
            yield "".join(c for c in value.casefold() if c.isalnum() or c == "@")
