import logging
from collections import Counter
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from fhir_sense.findings import SEVERITY_ORDER, Finding, Match
from fhir_sense.people import Person, person_from
from fhir_sense.reader import InputFile, Problem, fingerprint, read_file
from fhir_sense.rules.registry import Rule
from fhir_sense.store import Added, Store

log = logging.getLogger(__name__)


@dataclass
class Result:
    inputs: list[InputFile] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)
    problems: list[Problem] = field(default_factory=list)
    records: Counter[str] = field(default_factory=Counter)
    repeated: int = 0
    patients: int = 0
    rule_failures: Counter[str] = field(default_factory=Counter)

    @property
    def complete(self) -> bool:
        """False when something was skipped, so silence cannot be mistaken for a clean result."""
        return bool(self.records) and not self.problems and not self.rule_failures


def run(files: Sequence[Path], rules: Sequence[Rule]) -> Result:
    result = Result()
    with Store() as store:
        for path in files:
            _load(path, store, result)
        log.info("Read %d records from %d files", result.records.total(), len(files))
        result.findings = sorted(_check(store, rules, result), key=_position)
    log.info("Checked %d patients, %d findings", result.patients, len(result.findings))
    return result


def _load(path: Path, store: Store, result: Result) -> None:
    result.inputs.append(fingerprint(path))
    for item in read_file(path):
        if isinstance(item, Problem):
            result.problems.append(item)
            continue
        kind, added = item.record["resourceType"], store.add(item.record, item.source)
        if added is Added.NEW:
            result.records[kind] += 1
        elif added is Added.REPEATED:
            result.repeated += 1
        else:
            reason = f"another version of this {kind} was already read"
            result.problems.append(Problem(path.name, item.line, reason))


def _check(store: Store, rules: Sequence[Rule], result: Result) -> Iterator[Finding]:
    people: list[Person] = []
    for chart in store.charts():
        result.patients += 1
        if chart.patient and (person := person_from(chart.patient)):
            people.append(person)
        for rule in rules:
            if rule.check_chart:
                yield from _apply(rule, rule.check_chart, chart, chart.patient_id, result)
    for rule in rules:
        if rule.check_people:
            yield from _apply(rule, rule.check_people, people, "", result)


def _apply(rule: Rule, check, subject, patient: str, result: Result) -> Iterator[Finding]:
    """One failing rule must not hide what the others found, but it is always reported."""
    try:
        matches: Iterable[Match] = list(check(subject))
    except Exception as error:
        result.rule_failures[rule.id] += 1
        log.error("Rule %s failed on one patient: %s", rule.id, type(error).__name__)
        return
    for match in matches:
        yield Finding(rule.id, rule.evidence.version, rule.evidence.severity, patient, match)


def _position(finding: Finding) -> tuple:
    return SEVERITY_ORDER.index(finding.severity), finding.rule, finding.match.records
