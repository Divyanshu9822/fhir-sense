"""The record kept for each run: what was checked, with which rules, and how it ended.

It never holds patient values or record ids.
"""

import json
import os
import platform
from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from hashlib import sha256
from importlib.resources import files
from pathlib import Path
from uuid import uuid4

from fhir_sense import __version__
from fhir_sense.engine import Result
from fhir_sense.rules.registry import Rule

PRIVATE = 0o600


@dataclass(frozen=True)
class Settings:
    skipped_rules: tuple[str, ...]
    values_shown: bool
    fail_on: str
    as_of: str


def audit_record(
    result: Result,
    rules: Sequence[Rule],
    settings: Settings,
    started: datetime,
    exit_code: int,
    reports: Sequence[Path],
) -> dict:
    return {
        "run_id": str(uuid4()),
        "started": started.isoformat(timespec="seconds"),
        "finished": datetime.now(UTC).isoformat(timespec="seconds"),
        "tool": {"name": "fhir-sense", "version": __version__, "python": platform.python_version()},
        "rules": {rule.id: rule.evidence.version for rule in rules},
        "code_fingerprint": code_fingerprint(),
        "settings": asdict(settings),
        "inputs": [asdict(item) for item in result.inputs],
        "records": dict(sorted(result.records.items())),
        "repeated_records": result.repeated,
        "patients": result.patients,
        "findings": dict(sorted(Counter(f.rule for f in result.findings).items())),
        "unreadable": len(result.problems),
        "rule_failures": dict(result.rule_failures),
        "complete": result.complete,
        "exit_code": exit_code,
        "reports": [
            {"name": path.name, "sha256": sha256(path.read_bytes()).hexdigest()} for path in reports
        ],
    }


def code_fingerprint() -> str:
    """Covers every rule, evidence file and table, so two runs can be compared."""
    package = Path(str(files("fhir_sense")))
    digest = sha256()
    for path in sorted(package.rglob("*")):
        if path.suffix in {".py", ".yaml", ".gz"}:
            digest.update(path.relative_to(package).as_posix().encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()


def append_record(record: dict, path: Path) -> None:
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, PRIVATE)
    with os.fdopen(descriptor, "a", encoding="utf-8") as log:
        log.write(json.dumps(record) + "\n")


def write_private(path: Path, content: str) -> None:
    """Reports can identify patients, so only the current user may read them."""
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, PRIVATE)
    os.fchmod(descriptor, PRIVATE)
    with os.fdopen(descriptor, "w", encoding="utf-8") as report:
        report.write(content)
