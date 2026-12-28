import argparse
import logging
import sys
from collections.abc import Callable, Sequence
from datetime import UTC, date, datetime
from pathlib import Path

from fhir_sense import __version__
from fhir_sense.audit import Settings, append_record, audit_record, write_private
from fhir_sense.engine import Result, run
from fhir_sense.findings import SEVERITY_ORDER, Severity
from fhir_sense.reader import find_files
from fhir_sense.reports import as_html, as_json, as_outcome, as_sarif, as_text
from fhir_sense.rules.registry import Rule, all_rules

NEVER = "never"
DEFAULT_AUDIT_LOG = Path("fhir-sense-audit.jsonl")

CLEAN, FOUND, INCOMPLETE = 0, 1, 2


def main(arguments: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(arguments)
    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    try:
        return args.command(args)
    except (OSError, ValueError) as error:
        print(f"fhir-sense: {error}", file=sys.stderr)
        return INCOMPLETE


def _check(args: argparse.Namespace) -> int:
    started = datetime.now(UTC)
    rules = _chosen_rules(args.skip_rule)
    result = run(find_files(args.paths), rules, args.as_of, args.workers)
    reports = _write_reports(args, result, rules)
    exit_code = _exit_code(result, args.fail_on)
    settings = Settings(
        tuple(args.skip_rule), args.show_values, args.fail_on, args.as_of.isoformat()
    )
    append_record(
        audit_record(result, rules, settings, started, exit_code, reports), args.audit_log
    )
    print(as_text.render(result, {rule.id: rule.evidence.title for rule in rules}))
    return exit_code


def _chosen_rules(skipped: Sequence[str]) -> list[Rule]:
    unknown = set(skipped) - {rule.id for rule in all_rules()}
    if unknown:
        raise ValueError(f"unknown rule: {', '.join(sorted(unknown))}")
    return [rule for rule in all_rules() if rule.id not in skipped]


def _write_reports(args: argparse.Namespace, result: Result, rules: list[Rule]) -> list[Path]:
    renderers: list[tuple[Path | None, Callable[[], str]]] = [
        (args.json, lambda: as_json.render(result, args.show_values)),
        (args.html, lambda: as_html.render(result, rules, args.show_values)),
        (args.sarif, lambda: as_sarif.render(result, rules, args.show_values)),
        (args.outcome, lambda: as_outcome.render(result, args.show_values)),
    ]
    written = []
    for path, render in renderers:
        if path:
            write_private(path, render())
            written.append(path)
    return written


def _exit_code(result: Result, fail_on: str) -> int:
    if not result.complete:
        return INCOMPLETE
    if fail_on == NEVER:
        return CLEAN
    serious = SEVERITY_ORDER[: SEVERITY_ORDER.index(Severity(fail_on)) + 1]
    return FOUND if any(f.severity in serious for f in result.findings) else CLEAN


def _list_rules(args: argparse.Namespace) -> int:
    for rule in all_rules():
        print(f"{rule.id:27} {rule.evidence.severity:7} {rule.evidence.title}")
    return CLEAN


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fhir-sense",
        description="Finds FHIR records that are valid but make no sense. Not for patient care.",
    )
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("-v", "--verbose", action="store_true", help="show progress")
    commands = parser.add_subparsers(required=True)

    check = commands.add_parser("check", help="check files or folders of FHIR records")
    check.set_defaults(command=_check)
    check.add_argument("paths", type=Path, nargs="+", help="NDJSON, JSON or Bundle files")
    check.add_argument("--json", type=Path, metavar="FILE", help="write a JSON report")
    check.add_argument("--html", type=Path, metavar="FILE", help="write a web page")
    check.add_argument("--outcome", type=Path, metavar="FILE", help="write an OperationOutcome")
    check.add_argument("--sarif", type=Path, metavar="FILE", help="write SARIF for code hosts")
    check.add_argument(
        "--show-values", action="store_true", help="include patient values in the reports"
    )
    check.add_argument(
        "--fail-on",
        choices=[*SEVERITY_ORDER, NEVER],
        default=NEVER,
        help="exit with 1 when a finding is at least this severe (default: never)",
    )
    check.add_argument(
        "--as-of",
        type=date.fromisoformat,
        default=date.today(),
        metavar="YYYY-MM-DD",
        help="treat this as today, so an old export gives the same result again",
    )
    check.add_argument("--skip-rule", action="append", default=[], metavar="ID")
    check.add_argument(
        "--workers",
        type=int,
        choices=range(1, 65),
        metavar="N",
        help="processes to use (default: 1 for small inputs, up to 4 for large ones)",
    )
    check.add_argument(
        "--audit-log",
        type=Path,
        default=DEFAULT_AUDIT_LOG,
        metavar="FILE",
        help=f"where to add the record of this run (default: {DEFAULT_AUDIT_LOG})",
    )

    rules = commands.add_parser("rules", help="list the rules")
    rules.set_defaults(command=_list_rules)
    return parser
