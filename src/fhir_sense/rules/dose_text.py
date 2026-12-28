import re
from collections.abc import Iterator

from fhir_sense.chart import Chart
from fhir_sense.fhir import Record, as_dict, as_dicts, as_text, name_of, quantity
from fhir_sense.findings import Match
from fhir_sense.rules.registry import chart_rule

WORDS = {
    "half": 0.5,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
}
NUMBER = rf"(\d+(?:\.\d+)?|\d+/\d+|{'|'.join(WORDS)})"
UNITS = {
    "tablet": r"tab(?:let)?s?|pills?",
    "capsule": r"cap(?:sule)?s?",
    "mg": r"mgs?|milligrams?",
    "mL": r"mls?|millilit(?:er|re)s?",
}
UNIT_CODES = {
    "{tbl}": "tablet",
    "{tablet}": "tablet",
    "tablet": "tablet",
    "tablets": "tablet",
    "tab": "tablet",
    "{capsule}": "capsule",
    "{cap}": "capsule",
    "capsule": "capsule",
    "capsules": "capsule",
    "cap": "capsule",
    "mg": "mg",
    "ml": "mL",
}
COUNTED = re.compile(rf"\b(?:{UNITS['tablet']}|{UNITS['capsule']})\b")
# In "2 tablets (325 mg each)" the milligrams are the strength of one tablet, not the dose.
STRENGTH_UNITS = {"mg"}
ALLOWED_GAP = 0.01


@chart_rule("dose-text-mismatch")
def check(chart: Chart) -> Iterator[Match]:
    for order in chart.of("MedicationRequest"):
        for dosage in as_dicts(order.get("dosageInstruction")):
            text = as_text(dosage.get("text"))
            for amount, unit in _coded_doses(dosage):
                written = _written_doses(text, unit)
                if written and not any(low <= amount <= high for low, high in written):
                    yield Match(
                        records=(name_of(order),),
                        message="The dose field and the dose text give different amounts.",
                        details={"field": f"{amount:g} {unit}", "text": text},
                        path="dosageInstruction",
                    )


def _coded_doses(dosage: Record) -> Iterator[tuple[float, str]]:
    for dose in as_dicts(dosage.get("doseAndRate")):
        found = quantity(as_dict(dose.get("doseQuantity")))
        if found and (unit := UNIT_CODES.get(found[1].lower())):
            yield found[0], unit


def _written_doses(text: str, unit: str) -> list[tuple[float, float]]:
    """Amounts written in the same unit, each as a range, since "1-2 tablets" allows both."""
    if unit in STRENGTH_UNITS and COUNTED.search(text.lower()):
        return []
    pattern = rf"\b{NUMBER}(?:\s*(?:-|to|or)\s*{NUMBER})?[\s-]*(?:{UNITS[unit]})\b"
    return [
        (_number(low) - ALLOWED_GAP, _number(high or low) + ALLOWED_GAP)
        for low, high in re.findall(pattern, text.lower())
    ]


def _number(text: str) -> float:
    if "/" in text:
        top, bottom = map(float, text.split("/"))
        return top / bottom if bottom else top
    return WORDS.get(text) or float(text)
