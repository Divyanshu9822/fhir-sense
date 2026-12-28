from datetime import date

import pytest

from fhir_sense.chart import Chart
from fhir_sense.findings import Match
from fhir_sense.rules.registry import all_rules

AS_OF = date(2026, 12, 1)


@pytest.fixture
def check():
    """Runs one rule on one patient's records and returns what it reports."""

    def run(rule_id: str, *records: dict) -> list[Match]:
        rule = next(rule for rule in all_rules() if rule.id == rule_id)
        return list(rule.check_chart(Chart("p1", records, AS_OF)))

    return run
