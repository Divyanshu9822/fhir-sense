from collections import Counter

from fhir_sense.engine import Result
from fhir_sense.findings import SEVERITY_ORDER

EXAMPLES = 3


def render(result: Result, titles: dict[str, str]) -> str:
    """A summary for the terminal. Files hold the full list."""
    lines = [
        f"Checked {result.records.total():,} records from {result.patients:,} patients.",
        "",
    ]
    counts = Counter((finding.severity, finding.rule) for finding in result.findings)
    for severity in SEVERITY_ORDER:
        for (level, rule), count in sorted(counts.items()):
            if level == severity:
                lines.append(f"{severity.upper():7} {count:>6,}  {titles[rule]} ({rule})")
                examples = [f for f in result.findings if f.rule == rule][:EXAMPLES]
                lines += [f"{'':16}{', '.join(f.match.records[:2])}" for f in examples]
    if not result.findings:
        lines.append("No findings.")
    lines += _gaps(result)
    return "\n".join(lines)


def _gaps(result: Result) -> list[str]:
    lines = []
    if not result.records:
        lines += ["", "INCOMPLETE: no FHIR records were found."]
    if result.problems:
        first = result.problems[0]
        lines += [
            "",
            f"INCOMPLETE: {len(result.problems):,} items could not be checked. "
            f"First: {first.file}, line {first.line}, {first.reason}.",
        ]
    for rule, count in result.rule_failures.items():
        lines += ["", f"INCOMPLETE: rule {rule} failed on {count:,} patients."]
    if result.repeated:
        lines += ["", f"{result.repeated:,} identical copies of records were skipped."]
    return lines
