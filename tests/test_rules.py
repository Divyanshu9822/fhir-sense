from pathlib import Path

import pytest

from fhir_sense.rules.registry import all_rules

TESTS = Path(__file__).parent / "rules"


@pytest.mark.parametrize("rule", all_rules(), ids=lambda rule: rule.id)
def test_every_rule_has_a_source_and_both_kinds_of_test(rule):
    assert rule.evidence.sources
    assert all(source.url.startswith("https://") for source in rule.evidence.sources)
    assert rule.evidence.exceptions
    tests = (TESTS / f"test_{rule.id.replace('-', '_')}.py").read_text()
    assert "def test_flags" in tests
    assert "def test_ignores" in tests
