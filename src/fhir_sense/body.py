"""Works out what most likely went wrong when a height, weight and BMI do not fit together."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from statistics import median

from fhir_sense.fhir import LOINC, Record, code_in, day_of, quantity
from fhir_sense.knowledge.units import LENGTHS_IN_CM, WEIGHTS_IN_KG

WEIGHT_CODES = {"29463-7", "3141-9", "3142-7"}
HEIGHT_CODES = {"8302-2", "3137-7", "3138-5", "8306-3"}
BMI_CODES = {"39156-5"}
BMI_UNITS = {"kg/m2": 1.0}

POUNDS_PER_KG = 2.2046
ADULT_AGE = 20
ADULT_HEIGHT_JUMP_CM = 20
STEADY_HEIGHT_CM = 10
INFANT_AGE = 1
MAX_GAP_WHILE_GROWING = 366
NEIGHBOURS = 2

# How far a value may sit from the expected one, as a share of it.
USUAL_CHANGE = 0.35
REPAIRED_FIT = 0.15
BMI_FIT = 0.03
BMI_DISAGREES = 0.05
SMALLEST_BMI_GAP = 1.0


class Slip(Enum):
    SWAPPED = "height and weight swapped"
    DECIMAL = "misplaced decimal point"
    POUNDS = "pounds recorded as kilograms"
    HEIGHT = "adult height far from other visits"
    BMI = "BMI does not follow"


@dataclass
class BodyVisit:
    day: date
    age: float | None
    weight: float | None = None
    height: float | None = None
    bmi: float | None = None
    weight_in_kg: bool = False
    records: dict[str, Record] = field(default_factory=dict)
    slip: Slip | None = None


def visits_in(
    observations: Iterable[Record], age_on: Callable[[date], float | None]
) -> list[BodyVisit]:
    visits: dict[str, BodyVisit] = {}
    for record in observations:
        day = day_of(record.get("effectiveDateTime"))
        measured = _measurement(record)
        if day and measured:
            kind, value = measured
            visit = visits.setdefault(record["effectiveDateTime"], BodyVisit(day, age_on(day)))
            setattr(visit, kind, value)
            visit.records[kind] = record
            if kind == "weight":
                visit.weight_in_kg = quantity(record["valueQuantity"])[1] == "kg"
    ordered = sorted(visits.values(), key=lambda visit: visit.day)
    for position, visit in enumerate(ordered):
        visit.slip = _diagnose(visit, ordered[:position], ordered[position + 1 :])
    return ordered


def _measurement(record: Record) -> tuple[str, float] | None:
    code, found = code_in(record.get("code"), LOINC), quantity(record.get("valueQuantity"))
    if not code or not found or found[0] <= 0:
        return None
    for kind, codes, units in (
        ("weight", WEIGHT_CODES, WEIGHTS_IN_KG),
        ("height", HEIGHT_CODES, LENGTHS_IN_CM),
        ("bmi", BMI_CODES, BMI_UNITS),
    ):
        if code in codes and found[1] in units:
            return kind, found[0] * units[found[1]]
    return None


def _diagnose(visit: BodyVisit, before: list[BodyVisit], after: list[BodyVisit]) -> Slip | None:
    usual_weight = _expected("weight", visit, before, after)
    usual_height = _expected("height", visit, before, after)

    def suits(weight: float, height: float | None) -> bool:
        """A repair is accepted when it matches the patient's history or the recorded BMI."""
        if usual_weight and _close(weight, usual_weight, REPAIRED_FIT):
            return (
                usual_height is None or height is None or _close(height, usual_height, REPAIRED_FIT)
            )
        return bool(height and visit.bmi and _close(_bmi(weight, height), visit.bmi, BMI_FIT))

    if visit.weight and not _looks_right(visit, usual_weight):
        if visit.height and suits(visit.height, visit.weight):
            return Slip.SWAPPED
        if any(suits(visit.weight * factor, visit.height) for factor in (10, 0.1)):
            return Slip.DECIMAL
        in_kg = visit.weight / POUNDS_PER_KG
        if visit.weight_in_kg and (
            suits(in_kg, visit.height) or _matches_only_neighbour(in_kg, visit, before, after)
        ):
            return Slip.POUNDS
    if _height_jumps(visit, before, after):
        return Slip.HEIGHT
    return Slip.BMI if _bmi_disagrees(visit) else None


def _height_jumps(visit: BodyVisit, before: list[BodyVisit], after: list[BodyVisit]) -> bool:
    if not visit.height or visit.age is None or visit.age < ADULT_AGE:
        return False
    heights = [v.height for v in _nearest("height", visit, before, after)]
    if len(heights) < 2:
        return False
    usual = median(heights)
    steady = [height for height in heights if abs(height - usual) <= STEADY_HEIGHT_CM]
    return len(steady) * 2 > len(heights) and abs(visit.height - usual) > ADULT_HEIGHT_JUMP_CM


def _nearest(
    kind: str, visit: BodyVisit, before: list[BodyVisit], after: list[BodyVisit]
) -> list[BodyVisit]:
    earlier = [v for v in reversed(before) if getattr(v, kind) and _is_near(v, visit)]
    later = [v for v in after if getattr(v, kind) and _is_near(v, visit)]
    return earlier[:NEIGHBOURS] + later[:NEIGHBOURS]


def _matches_only_neighbour(
    in_kg: float, visit: BodyVisit, before: list[BodyVisit], after: list[BodyVisit]
) -> bool:
    """With two weights, the larger is the suspect, since pounds always give a larger number."""
    others = [v for v in before + after if v.weight and _is_near(v, visit)]
    if len(others) != 1 or abs((others[0].day - visit.day).days) > MAX_GAP_WHILE_GROWING:
        return False
    past_infancy = all(v.age is not None and v.age >= INFANT_AGE for v in (visit, others[0]))
    return past_infancy and _close(in_kg, others[0].weight, REPAIRED_FIT)


def _looks_right(visit: BodyVisit, usual_weight: float | None) -> bool:
    if usual_weight:
        return _close(visit.weight, usual_weight, USUAL_CHANGE)
    return bool(visit.bmi and visit.height) and not _bmi_disagrees(visit)


def _bmi_disagrees(visit: BodyVisit) -> bool:
    if not (visit.weight and visit.height and visit.bmi):
        return False
    gap = abs(_bmi(visit.weight, visit.height) - visit.bmi)
    return gap > max(SMALLEST_BMI_GAP, BMI_DISAGREES * visit.bmi)


def _expected(
    kind: str, visit: BodyVisit, before: list[BodyVisit], after: list[BodyVisit]
) -> float | None:
    """What nearby visits suggest, but only when they agree, since any one of them may be wrong."""
    earlier = [v for v in reversed(before) if getattr(v, kind) and _is_near(v, visit)][:NEIGHBOURS]
    later = [v for v in after if getattr(v, kind) and _is_near(v, visit)][:NEIGHBOURS]
    if (visit.age is None or visit.age < INFANT_AGE) and not (earlier and later):
        return None
    if earlier and later and _agree(getattr(earlier[0], kind), getattr(later[0], kind)):
        span = (later[0].day - earlier[0].day).days or 1
        share = (visit.day - earlier[0].day).days / span
        return getattr(earlier[0], kind) * (1 - share) + getattr(later[0], kind) * share
    values = [getattr(v, kind) for v in earlier + later]
    if len(values) < 2:
        return None
    middle = median(values)
    agreeing = [value for value in values if _agree(value, middle)]
    return middle if len(agreeing) * 2 > len(values) else None


def _is_near(other: BodyVisit, visit: BodyVisit) -> bool:
    """A growing child can only be compared with visits close by."""
    if visit.age is not None and visit.age >= ADULT_AGE:
        return other.age is not None and other.age >= ADULT_AGE
    return abs((other.day - visit.day).days) <= MAX_GAP_WHILE_GROWING


def _agree(first: float, second: float) -> bool:
    return _close(first, second, USUAL_CHANGE)


def _bmi(weight: float, height: float) -> float:
    return weight / (height / 100) ** 2


def _close(value: float, target: float, share: float) -> bool:
    return abs(value - target) <= share * target
