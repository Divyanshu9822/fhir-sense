from collections import defaultdict
from collections.abc import Sequence
from html import escape

from fhir_sense import __version__
from fhir_sense.engine import Result
from fhir_sense.findings import Finding
from fhir_sense.rules.registry import Rule

MOST_ROWS = 200

STYLE = """
:root { color-scheme: light dark; --line: #8884; --quiet: #777; --high: #c0392b;
  --medium: #b9770e; --low: #5d6d7e; }
body { font: 15px/1.5 system-ui, sans-serif; max-width: 60rem; margin: 2rem auto; padding: 0 1rem; }
h1 { font-size: 1.5rem; margin-bottom: 0; }
.quiet { color: var(--quiet); }
.warning { border-left: 4px solid var(--high); padding: .25rem 1rem; }
.counts { display: flex; gap: 2.5rem; margin: 1.5rem 0; }
.counts b { display: block; font-size: 1.6rem; }
details { border-top: 1px solid var(--line); padding: .6rem 0; }
summary { cursor: pointer; font-weight: 600; }
.high { color: var(--high); } .medium { color: var(--medium); } .low { color: var(--low); }
.scroll { overflow-x: auto; }
table { border-collapse: collapse; width: 100%; font-size: .85rem; }
td, th { text-align: left; vertical-align: top; padding: .35rem .75rem .35rem 0;
  border-top: 1px solid var(--line); }
code { overflow-wrap: anywhere; }
"""


def render(result: Result, rules: Sequence[Rule], show_values: bool) -> str:
    by_rule: dict[str, list[Finding]] = defaultdict(list)
    for finding in result.findings:
        by_rule[finding.rule].append(finding)
    evidence = {rule.id: rule for rule in rules}
    sections = [_section(evidence[rule], found, show_values) for rule, found in by_rule.items()]
    return f"""<!DOCTYPE html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>fhir-sense report</title>
<style>{STYLE}</style>
<h1>fhir-sense report</h1>
<p class="quiet">Version {__version__}. For a person to review.
Findings can be wrong, and an empty report does not mean the data is right.
Not for patient care.</p>
{_gaps(result)}
<div class="counts">
  <span><b>{result.records.total():,}</b>records</span>
  <span><b>{result.patients:,}</b>patients</span>
  <span><b>{len(result.findings):,}</b>findings</span>
</div>
{"".join(sections) or "<p>No findings.</p>"}
</html>
"""


def _section(rule: Rule, findings: list[Finding], show_values: bool) -> str:
    facts = rule.evidence
    rows = "".join(_row(finding, show_values) for finding in findings[:MOST_ROWS])
    hidden = len(findings) - MOST_ROWS
    more = f'<p class="quiet">{hidden:,} more are in the JSON report.</p>' if hidden > 0 else ""
    exceptions = "".join(f"<li>{escape(text)}</li>" for text in facts.exceptions)
    sources = ", ".join(
        f'<a href="{escape(source.url)}">{escape(source.title)}</a>' for source in facts.sources
    )
    details_heading = "<th>Details</th>" if show_values else ""
    return f"""<details>
<summary><span class="{facts.severity}">{facts.severity.capitalize()}</span>
{escape(facts.title)} ({len(findings):,})</summary>
<p>{escape(facts.why)}</p>
<p><b>How it is found:</b> {escape(facts.how)}</p>
<p><b>When it can be wrong:</b></p><ul>{exceptions}</ul>
<p class="quiet">Rule <code>{rule.id}</code>, version {facts.version}. Sources: {sources}</p>
<div class="scroll"><table><tr><th>Records</th>{details_heading}</tr>{rows}</table></div>{more}
</details>
"""


def _row(finding: Finding, show_values: bool) -> str:
    records = "<br>".join(f"<code>{escape(name)}</code>" for name in finding.match.records)
    cells = f"<td>{records}</td>"
    if show_values:
        shown = (f"{k}: {v}" for k, v in finding.match.details.items() if v)
        cells += f"<td>{'<br>'.join(map(escape, shown))}</td>"
    return f"<tr>{cells}</tr>"


def _gaps(result: Result) -> str:
    if result.complete:
        return ""
    failures = result.rule_failures.total()
    return (
        '<p class="warning"><b>This check is incomplete.</b> '
        f"{len(result.problems):,} items could not be read and {failures:,} rule checks failed. "
        f"{'No FHIR records were found.' if not result.records else ''}</p>"
    )
