import json

from fhir_sense.engine import Result
from fhir_sense.findings import Finding

FORMAT_VERSION = 1


def render(result: Result, show_values: bool) -> str:
    content = {
        "format_version": FORMAT_VERSION,
        "complete": result.complete,
        "values_shown": show_values,
        "findings": [_finding(finding, show_values) for finding in result.findings],
        "problems": [
            {"file": problem.file, "line": problem.line, "reason": problem.reason}
            for problem in result.problems
        ],
    }
    return json.dumps(content, indent=2) + "\n"


def _finding(finding: Finding, show_values: bool) -> dict:
    content = {
        "rule": finding.rule,
        "rule_version": finding.rule_version,
        "severity": finding.severity,
        "patient": finding.patient or None,
        "records": list(finding.match.records),
        "path": finding.match.path,
        "message": finding.match.message,
    }
    return content | {"details": finding.match.details} if show_values else content
