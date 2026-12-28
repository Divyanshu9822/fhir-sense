from collections import defaultdict
from collections.abc import Iterable
from datetime import date
from functools import cached_property

from fhir_sense.body import BodyVisit, visits_in
from fhir_sense.fhir import Record, day_of, is_retracted
from fhir_sense.labs import Comparison, compare_results

DAYS_PER_YEAR = 365.25

# Other types are counted but not kept, which makes large exports much faster to check.
TYPES_RULES_READ = frozenset(
    {
        "AllergyIntolerance",
        "Condition",
        "Encounter",
        "MedicationRequest",
        "MedicationStatement",
        "Observation",
        "Patient",
        "Procedure",
    }
)


class Chart:
    """Everything known about one patient, without records marked as entered in error."""

    def __init__(self, patient_id: str, records: Iterable[Record], as_of: date):
        self.patient_id = patient_id
        self.as_of = as_of
        self._by_type: dict[str, list[Record]] = defaultdict(list)
        for record in records:
            if not is_retracted(record):
                self._by_type[record["resourceType"]].append(record)

    def of(self, resource_type: str) -> list[Record]:
        if resource_type not in TYPES_RULES_READ:
            raise ValueError(f"Add {resource_type} to TYPES_RULES_READ first")
        return self._by_type.get(resource_type, [])

    @cached_property
    def patient(self) -> Record | None:
        patients = self.of("Patient")
        return patients[0] if patients else None

    @cached_property
    def birth_date(self) -> date | None:
        return day_of(self.patient.get("birthDate")) if self.patient else None

    def age_on(self, day: date) -> float | None:
        return (day - self.birth_date).days / DAYS_PER_YEAR if self.birth_date else None

    @cached_property
    def body_visits(self) -> list[BodyVisit]:
        return visits_in(self.of("Observation"), self.age_on)

    @cached_property
    def lab_comparisons(self) -> list[Comparison]:
        return list(compare_results(self.of("Observation")))
