from dataclasses import dataclass, field
from enum import StrEnum


class Severity(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


SEVERITY_ORDER = tuple(Severity)


@dataclass(frozen=True)
class Match:
    """What a rule reports. The message never contains patient values, the details may."""

    records: tuple[str, ...]
    message: str
    details: dict[str, str] = field(default_factory=dict)
    path: str = ""


@dataclass(frozen=True)
class Finding:
    rule: str
    rule_version: int
    severity: Severity
    patient: str
    match: Match
