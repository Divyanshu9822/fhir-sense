"""Groups lab results by test and compares each one with the patient's others."""

from bisect import bisect_left
from collections import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from functools import cache
from importlib.resources import files

import yaml

from fhir_sense.fhir import LOINC, Record, code_in, quantity
from fhir_sense.knowledge.units import conversion

ENOUGH_HISTORY = 3
STEADY_SPREAD = 3


@dataclass(frozen=True)
class Analyte:
    name: str
    unit: str
    codes: tuple[str, ...]
    possible: tuple[float, float]
    common: tuple[float, float]
    steady: bool = False

    def is_possible(self, value: float) -> bool:
        return self.possible[0] <= value <= self.possible[1]

    def is_common(self, value: float) -> bool:
        return self.common[0] <= value <= self.common[1]


@dataclass(frozen=True)
class Result:
    record: Record
    recorded: float
    recorded_unit: str
    factor: float
    analyte: Analyte | None

    @property
    def value(self) -> float:
        return self.recorded * self.factor


@dataclass(frozen=True)
class Comparison:
    """A result beside the patient's typical value, which is absent when history is thin."""

    result: Result
    usual: float | None

    def details(self) -> dict[str, str]:
        result = self.result
        usual = f"{self.usual / result.factor:.4g} {result.recorded_unit}" if self.usual else ""
        return {
            "recorded": f"{result.recorded:g} {result.recorded_unit}",
            "patient's usual": usual,
        }


@cache
def analytes_by_code() -> dict[str, Analyte]:
    text = (files("fhir_sense.knowledge") / "data" / "labs.yaml").read_text(encoding="utf-8")
    table = {}
    for name, facts in yaml.safe_load(text)["analytes"].items():
        analyte = Analyte(
            name, **{k: tuple(v) if isinstance(v, list) else v for k, v in facts.items()}
        )
        table |= dict.fromkeys(analyte.codes, analyte)
    return table


def compare_results(observations: Iterable[Record]) -> Iterator[Comparison]:
    """Compares each numeric result with the same patient's other results for that test."""
    groups: dict[tuple[str, str], list[Result]] = defaultdict(list)
    for record in observations:
        code, found = code_in(record.get("code"), LOINC), quantity(record.get("valueQuantity"))
        if not code or not found or found[0] <= 0 or not found[1]:
            continue
        value, unit = found
        analyte = analytes_by_code().get(code)
        target = analyte.unit if analyte else _base_unit(unit)
        factor = conversion(unit, target)
        if factor is not None:
            key = analyte.name if analyte else code
            groups[key, target].append(Result(record, value, unit, factor, analyte))
    for group in groups.values():
        ordered = sorted(result.value for result in group)
        for result in group:
            yield Comparison(result, _believable(result, _usual_without(result.value, ordered)))


def _usual_without(value: float, ordered: list[float]) -> float | None:
    """The middle of the other values, only when those agree with each other."""
    count = len(ordered) - 1
    if count < ENOUGH_HISTORY:
        return None
    skipped = bisect_left(ordered, value)

    def other(position: int) -> float:
        return ordered[position + (position >= skipped)]

    middle = (other((count - 1) // 2) + other(count // 2)) / 2
    agree = middle / STEADY_SPREAD < other(0) and other(count - 1) < middle * STEADY_SPREAD
    return middle if agree else None


def _believable(result: Result, usual: float | None) -> float | None:
    """A history that is itself impossible means every result has the same mistake."""
    analyte = result.analyte
    return None if usual and analyte and not analyte.is_possible(usual) else usual


def _base_unit(unit: str) -> str:
    return next((base for base in ("g/L", "mol/L") if conversion(unit, base)), unit)
