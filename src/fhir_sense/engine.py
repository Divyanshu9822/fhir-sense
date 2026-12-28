import logging
import os
from collections import Counter
from collections.abc import Iterator, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from datetime import date
from itertools import repeat
from multiprocessing import get_context
from pathlib import Path

from fhir_sense.findings import SEVERITY_ORDER, Finding, Match
from fhir_sense.people import Person, person_from
from fhir_sense.reader import InputFile, Place, Problem, fingerprint, read_file
from fhir_sense.rules.registry import Rule, all_rules
from fhir_sense.store import Added, Share, Store, charts_in

log = logging.getLogger(__name__)


WORTH_SPLITTING = 50_000
MOST_WORKERS = 4
SHARES_PER_WORKER = 4


@dataclass
class Outcome:
    """What one process found in its share of the patients."""

    findings: list[Finding] = field(default_factory=list)
    people: list[Person] = field(default_factory=list)
    patients: int = 0
    rule_failures: Counter[str] = field(default_factory=Counter)


@dataclass
class Result:
    inputs: list[InputFile] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)
    problems: list[Problem] = field(default_factory=list)
    places: dict[str, Place] = field(default_factory=dict)
    records: Counter[str] = field(default_factory=Counter)
    repeated: int = 0
    patients: int = 0
    rule_failures: Counter[str] = field(default_factory=Counter)

    @property
    def complete(self) -> bool:
        """False when something was skipped, so silence cannot be mistaken for a clean result."""
        return bool(self.records) and not self.problems and not self.rule_failures


def run(
    files: Sequence[Path], rules: Sequence[Rule], as_of: date, workers: int | None = None
) -> Result:
    result = Result()
    with Store() as store:
        for number, path in enumerate(files):
            _load(path, number, store, result)
        total = result.records.total()
        log.info("Read %d records from %d files", total, len(files))
        _check(store, rules, as_of, result, workers or _workers_for(total))
        named = {name for finding in result.findings for name in finding.match.records}
        result.places = {
            name: Place(files[file], line) for name, (file, line) in store.places(named)
        }
    log.info("Checked %d patients, %d findings", result.patients, len(result.findings))
    return result


def _workers_for(records: int) -> int:
    """Starting a process takes longer than checking a small file."""
    if records < WORTH_SPLITTING:
        return 1
    return min(MOST_WORKERS, os.cpu_count() or 1)


def _load(path: Path, number: int, store: Store, result: Result) -> None:
    result.inputs.append(fingerprint(path))
    for item in read_file(path):
        if isinstance(item, Problem):
            result.problems.append(item)
            continue
        kind = item.record["resourceType"]
        added = store.add(item.record, item.source, number, item.line)
        if added is Added.NEW:
            result.records[kind] += 1
        elif added is Added.REPEATED:
            result.repeated += 1
        else:
            reason = f"another version of this {kind} was already read"
            result.problems.append(Problem(path, item.line, reason))


def _check(store: Store, rules: Sequence[Rule], as_of: date, result: Result, workers: int) -> None:
    store.index()
    shares = store.shares(workers * SHARES_PER_WORKER if workers > 1 else 1)
    outcomes = (
        _in_parallel(shares, rules, as_of, workers)
        if workers > 1
        else (_check_share(share, rules, as_of) for share in shares)
    )
    people: list[Person] = []
    for outcome in outcomes:
        result.patients += outcome.patients
        result.findings += outcome.findings
        result.rule_failures += outcome.rule_failures
        people += outcome.people
    whole = Outcome()
    for rule in rules:
        if rule.check_people:
            _apply(rule, rule.check_people, people, "", whole)
    result.findings += whole.findings
    result.rule_failures += whole.rule_failures
    result.findings.sort(key=_position)


def _in_parallel(
    shares: Sequence[Share], rules: Sequence[Rule], as_of: date, workers: int
) -> Iterator[Outcome]:
    rule_ids = [rule.id for rule in rules]
    with ProcessPoolExecutor(workers, mp_context=get_context("spawn")) as pool:
        yield from pool.map(_check_share_by_id, shares, repeat(rule_ids), repeat(as_of))


def _check_share_by_id(share: Share, rule_ids: Sequence[str], as_of: date) -> Outcome:
    """Functions registered as rules cannot be sent between processes, but their ids can."""
    return _check_share(share, [rule for rule in all_rules() if rule.id in rule_ids], as_of)


def _check_share(share: Share, rules: Sequence[Rule], as_of: date) -> Outcome:
    outcome = Outcome()
    for chart in charts_in(share, as_of):
        outcome.patients += 1
        if chart.patient and (person := person_from(chart.patient)):
            outcome.people.append(person)
        for rule in rules:
            if rule.check_chart:
                _apply(rule, rule.check_chart, chart, chart.patient_id, outcome)
    return outcome


def _apply(rule: Rule, check, subject, patient: str, outcome: Outcome) -> None:
    """One failing rule must not hide what the others found, but it is always reported."""
    try:
        matches: list[Match] = list(check(subject))
    except Exception as error:
        outcome.rule_failures[rule.id] += 1
        log.error("Rule %s failed on one patient: %s", rule.id, type(error).__name__)
        return
    outcome.findings += [
        Finding(rule.id, rule.evidence.version, rule.evidence.severity, patient, match)
        for match in matches
    ]


def _position(finding: Finding) -> tuple:
    return SEVERITY_ORDER.index(finding.severity), finding.rule, finding.match.records
