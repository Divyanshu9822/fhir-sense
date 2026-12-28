from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from functools import cache
from importlib import import_module
from importlib.resources import files
from pkgutil import iter_modules

import yaml

from fhir_sense.chart import Chart
from fhir_sense.findings import Match, Severity
from fhir_sense.people import Person

ChartCheck = Callable[[Chart], Iterator[Match]]
PeopleCheck = Callable[[Iterable[Person]], Iterator[Match]]


@dataclass(frozen=True)
class Source:
    title: str
    url: str


@dataclass(frozen=True)
class Evidence:
    """Why a rule exists and when it can be wrong. Kept apart from code so anyone can review it."""

    version: int
    title: str
    family: str
    severity: Severity
    kahn_category: str
    why: str
    how: str
    exceptions: tuple[str, ...]
    sources: tuple[Source, ...]


@dataclass(frozen=True)
class Rule:
    id: str
    evidence: Evidence
    check_chart: ChartCheck | None = None
    check_people: PeopleCheck | None = None


_chart_checks: dict[str, ChartCheck] = {}
_people_checks: dict[str, PeopleCheck] = {}


def chart_rule(rule_id: str) -> Callable[[ChartCheck], ChartCheck]:
    def register(check: ChartCheck) -> ChartCheck:
        _chart_checks[rule_id] = check
        return check

    return register


def people_rule(rule_id: str) -> Callable[[PeopleCheck], PeopleCheck]:
    def register(check: PeopleCheck) -> PeopleCheck:
        _people_checks[rule_id] = check
        return check

    return register


@cache
def all_rules() -> tuple[Rule, ...]:
    package = import_module("fhir_sense.rules")
    for module in iter_modules(package.__path__):
        import_module(f"{package.__name__}.{module.name}")
    rules = [Rule(i, load_evidence(i), check_chart=c) for i, c in _chart_checks.items()]
    rules += [Rule(i, load_evidence(i), check_people=c) for i, c in _people_checks.items()]
    return tuple(sorted(rules, key=lambda rule: rule.id))


def load_evidence(rule_id: str) -> Evidence:
    content = yaml.safe_load(_evidence_file(rule_id).read_text(encoding="utf-8"))
    return Evidence(
        **content
        | {
            "severity": Severity(content["severity"]),
            "exceptions": tuple(content["exceptions"]),
            "sources": tuple(Source(**source) for source in content["sources"]),
        }
    )


def _evidence_file(rule_id: str):
    return files("fhir_sense.evidence") / f"{rule_id}.yaml"
