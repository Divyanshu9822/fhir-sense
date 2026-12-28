"""Short ways to write FHIR records for tests. All of them are made up."""

from itertools import count

from fhir_sense.fhir import BIRTH_SEX, ICD10CM, LOINC, RXNORM, SNOMED, UCUM

_ids = count(1)


def record(kind: str, **fields) -> dict:
    base = {"resourceType": kind, "id": f"{kind.lower()}-{next(_ids)}"}
    if kind != "Patient":
        base["subject"] = {"reference": "Patient/p1"}
    return base | fields


def patient(birth_date="1980-05-01", sex="F", **fields) -> dict:
    extension = [{"url": BIRTH_SEX, "valueCode": sex}] if sex else []
    return record("Patient", id="p1", birthDate=birth_date, extension=extension) | fields


def observation(code: str, value: float, unit: str, day: str = "2024-01-01") -> dict:
    return record(
        "Observation",
        status="final",
        code={"coding": [{"system": LOINC, "code": code}]},
        effectiveDateTime=f"{day}T09:00:00-05:00",
        valueQuantity={"value": value, "unit": unit, "system": UCUM, "code": unit},
    )


def body(day: str, weight=None, height=None, bmi=None, weight_unit="kg") -> list[dict]:
    measured = (
        ("29463-7", weight, weight_unit),
        ("8302-2", height, "cm"),
        ("39156-5", bmi, "kg/m2"),
    )
    return [observation(code, value, unit, day) for code, value, unit in measured if value]


def order(code="197361", text="amlodipine 5 MG Oral Tablet", display=None, **fields) -> dict:
    coding = {"system": RXNORM, "code": code} | ({"display": display} if display else {})
    concept = {"coding": [coding], "text": text}
    defaults = {"status": "active", "intent": "order", "authoredOn": "2024-01-01"}
    return record("MedicationRequest", medicationCodeableConcept=concept, **defaults | fields)


def dosage(text: str, value: float, unit: str) -> list[dict]:
    dose = {"value": value, "unit": unit, "system": UCUM, "code": unit}
    return [{"text": text, "doseAndRate": [{"doseQuantity": dose}]}]


def allergy(code: str, category: str | None = None, status="active", system=SNOMED) -> dict:
    entry = record(
        "AllergyIntolerance",
        code={"coding": [{"system": system, "code": code}]},
        clinicalStatus={"coding": [{"code": status}]},
        patient={"reference": "Patient/p1"},
    )
    return entry | ({"category": [category]} if category else {})


def condition(code: str, system=SNOMED) -> dict:
    return record("Condition", code={"coding": [{"system": system, "code": code}]})


__all__ = [
    "ICD10CM",
    "LOINC",
    "RXNORM",
    "allergy",
    "body",
    "condition",
    "dosage",
    "observation",
    "order",
    "patient",
    "record",
]
