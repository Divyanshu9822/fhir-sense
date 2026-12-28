from collections.abc import Iterator
from functools import cache
from importlib.resources import files

import yaml

from fhir_sense.chart import Chart
from fhir_sense.fhir import ICD10CM, SNOMED, Record, birth_sex, codes_in, name_of
from fhir_sense.findings import Match
from fhir_sense.rules.registry import chart_rule

BIRTH_SEXES = {"F": "female", "M": "male"}


@cache
def _table() -> dict:
    path = files("fhir_sense.knowledge") / "data" / "conditions_by_sex.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))


@chart_rule("condition-sex-conflict")
def check(chart: Chart) -> Iterator[Match]:
    """Uses birth sex only. Gender says nothing about which organs a person has."""
    recorded = BIRTH_SEXES.get(birth_sex(chart.patient or {}) or "")
    if not recorded:
        return
    for condition in chart.of("Condition"):
        expected = _expected_sex(condition)
        if expected and expected != recorded:
            yield Match(
                records=(name_of(condition), name_of(chart.patient)),
                message="The condition does not fit the recorded birth sex. One may be wrong.",
                details={"birth sex": recorded, "condition occurs in": expected},
                path="code",
            )


def _expected_sex(condition: Record) -> str | None:
    concept = condition.get("code")
    for sex, codes in _table()["conditions"].items():
        if any(code in codes["snomed"] for code in codes_in(concept, SNOMED)):
            return sex
        if any(code.startswith(tuple(codes["icd10cm"])) for code in codes_in(concept, ICD10CM)):
            return sex
    return None
