from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime
from functools import cache
from importlib.resources import files

import yaml

from fhir_sense.chart import Chart
from fhir_sense.fhir import LOINC, Record, code_in, instant_of, name_of, quantity
from fhir_sense.findings import Match
from fhir_sense.knowledge.units import conversion
from fhir_sense.rules import lab_tenfold, lab_unit_scale
from fhir_sense.rules.registry import chart_rule

ROUNDING = 1.05


@dataclass(frozen=True)
class Total:
    name: str
    codes: tuple[str, ...]
    parts: tuple[str, ...]


@chart_rule("part-larger-than-total")
def check(chart: Chart) -> Iterator[Match]:
    samples: dict[datetime, dict[str, Record]] = defaultdict(dict)
    for result in chart.of("Observation"):
        code, taken = (
            code_in(result.get("code"), LOINC),
            instant_of(result.get("effectiveDateTime")),
        )
        if code in _codes() and taken and quantity(result.get("valueQuantity")):
            samples[taken][code] = result
    for results in samples.values():
        for total in _totals():
            whole = next((results[code] for code in total.codes if code in results), None)
            for code in total.parts:
                part = results.get(code)
                if whole and part and _is_larger(part, whole):
                    match = _match(part, whole, total.name)
                    if not _already_explained(chart) & set(match.records):
                        yield match


def _already_explained(chart: Chart) -> set[str]:
    """Results with a known slip. Reporting the pair would also blame the correct one."""
    slips = [*lab_tenfold.check(chart), *lab_unit_scale.check(chart)]
    return {name for match in slips for name in match.records}


def _is_larger(part: Record, whole: Record) -> bool:
    value, unit = quantity(part["valueQuantity"])
    limit, target = quantity(whole["valueQuantity"])
    factor = conversion(unit, target)
    return factor is not None and limit > 0 and value * factor > limit * ROUNDING


def _match(part: Record, whole: Record, name: str) -> Match:
    value, unit = quantity(part["valueQuantity"])
    limit, target = quantity(whole["valueQuantity"])
    return Match(
        records=(name_of(part), name_of(whole)),
        message=f"The result is larger than the {name} from the same sample.",
        details={"part": f"{value:g} {unit}", "total": f"{limit:g} {target}"},
        path="valueQuantity",
    )


@cache
def _totals() -> tuple[Total, ...]:
    path = files("fhir_sense.knowledge") / "data" / "lab_parts.yaml"
    entries = yaml.safe_load(path.read_text(encoding="utf-8"))["totals"]
    return tuple(Total(e["name"], tuple(e["codes"]), tuple(e["parts"])) for e in entries)


@cache
def _codes() -> frozenset[str]:
    return frozenset(code for total in _totals() for code in (*total.codes, *total.parts))
