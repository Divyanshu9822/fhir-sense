"""SARIF, the format code hosts such as GitHub use to show problems next to a file."""

import json
from collections.abc import Sequence
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote

from fhir_sense import __version__
from fhir_sense.engine import Result
from fhir_sense.findings import Finding, Severity
from fhir_sense.reader import Place
from fhir_sense.rules.registry import Rule

SCHEMA = "https://json.schemastore.org/sarif-2.1.0.json"
HOMEPAGE = "https://github.com/Divyanshu9822/fhir-sense"
LEVEL = {Severity.HIGH: "error", Severity.MEDIUM: "warning", Severity.LOW: "note"}


def render(result: Result, rules: Sequence[Rule], show_values: bool) -> str:
    positions = {rule.id: position for position, rule in enumerate(rules)}
    run = {
        "tool": {
            "driver": {
                "name": "fhir-sense",
                "version": __version__,
                "informationUri": HOMEPAGE,
                "rules": [_rule(rule) for rule in rules],
            }
        },
        "invocations": [
            {
                "executionSuccessful": result.complete,
                "toolExecutionNotifications": _notifications(result),
            }
        ],
        "results": [
            _finding(finding, positions[finding.rule], result.places, show_values)
            for finding in result.findings
        ],
    }
    return json.dumps({"$schema": SCHEMA, "version": "2.1.0", "runs": [run]}, indent=2) + "\n"


def _rule(rule: Rule) -> dict:
    evidence = rule.evidence
    return {
        "id": rule.id,
        "shortDescription": {"text": evidence.title},
        "fullDescription": {"text": evidence.why},
        "help": {"text": " ".join([evidence.how, "Can be wrong:", *evidence.exceptions])},
        "helpUri": evidence.sources[0].url,
        "defaultConfiguration": {"level": LEVEL[evidence.severity]},
    }


def _finding(finding: Finding, position: int, places: dict[str, Place], show_values: bool) -> dict:
    match = finding.match
    text = f"{match.message} {', '.join(match.records)}"
    if show_values and match.details:
        text += f" ({'; '.join(f'{key}: {value}' for key, value in match.details.items())})"
    locations = [
        _location(places[name]) | {"logicalLocations": [{"fullyQualifiedName": name}]}
        for name in match.records
        if name in places
    ]
    content = {
        "ruleId": finding.rule,
        "ruleIndex": position,
        "level": LEVEL[finding.severity],
        "message": {"text": text},
        "locations": locations[:1],
        "partialFingerprints": {"records/v1": _fingerprint(finding)},
    }
    if others := locations[1:]:
        content["relatedLocations"] = others
    return content


def _notifications(result: Result) -> list[dict]:
    unread = [
        {
            "level": "error",
            "message": {"text": problem.reason},
            "locations": [_location(Place(problem.path, problem.line))],
        }
        for problem in result.problems
    ]
    failed = [
        {"level": "error", "message": {"text": f"Rule {rule} failed on {count} patients."}}
        for rule, count in result.rule_failures.items()
    ]
    return unread + failed


def _location(place: Place) -> dict:
    return {
        "physicalLocation": {
            "artifactLocation": {"uri": _uri(place.path)},
            "region": {"startLine": max(place.line, 1)},
        }
    }


def _uri(path: Path) -> str:
    """Relative to the working folder. Outside it, only the name, to keep home folders private."""
    absolute, here = path.resolve(), Path.cwd().resolve()
    inside = absolute.is_relative_to(here)
    return quote(absolute.relative_to(here).as_posix() if inside else path.name)


def _fingerprint(finding: Finding) -> str:
    """Lets a code host recognise the same finding after lines have moved."""
    return sha256("|".join([finding.rule, *finding.match.records]).encode()).hexdigest()
