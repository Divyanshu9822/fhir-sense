"""FHIR OperationOutcome, the standard way to report problems with FHIR data."""

import json

from fhir_sense.engine import Result
from fhir_sense.findings import Finding, Severity

RULES = "https://github.com/Divyanshu9822/fhir-sense/rules"
OUTCOME_SEVERITY = {
    Severity.HIGH: "error",
    Severity.MEDIUM: "warning",
    Severity.LOW: "information",
}


def render(result: Result, show_values: bool) -> str:
    issues = [_issue(finding, show_values) for finding in result.findings]
    issues += [
        {
            "severity": "error",
            "code": "incomplete",
            "diagnostics": f"{problem.file}, line {problem.line}: {problem.reason}",
        }
        for problem in result.problems
    ]
    issues += [
        {
            "severity": "error",
            "code": "exception",
            "diagnostics": f"Rule {rule} failed on {count} patients.",
        }
        for rule, count in result.rule_failures.items()
    ]
    nothing_wrong = {
        "severity": "information",
        "code": "informational",
        "diagnostics": "No findings.",
    }
    outcome = {"resourceType": "OperationOutcome", "issue": issues or [nothing_wrong]}
    return json.dumps(outcome, indent=2) + "\n"


def _issue(finding: Finding, show_values: bool) -> dict:
    issue = {
        "severity": OUTCOME_SEVERITY[finding.severity],
        "code": "business-rule",
        "details": {
            "coding": [{"system": RULES, "code": finding.rule}],
            "text": finding.match.message,
        },
        "expression": _expressions(finding),
    }
    if show_values and finding.match.details:
        shown = finding.match.details.items()
        issue["diagnostics"] = "; ".join(f"{key}: {value}" for key, value in shown if value)
    return issue


def _expressions(finding: Finding) -> list[str]:
    """The path belongs to the first record. Others of the same type share it."""
    main_type = finding.match.records[0].split("/", 1)[0]
    expressions = []
    for name in finding.match.records:
        kind, record_id = name.split("/", 1)
        escaped = record_id.replace("\\", "\\\\").replace("'", "\\'")
        path = f".{finding.match.path}" if kind == main_type and finding.match.path else ""
        expressions.append(f"{kind}.where(id = '{escaped}'){path}")
    return expressions
