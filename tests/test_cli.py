import json
import stat

import pytest

from fhir_sense import engine
from fhir_sense.cli import main
from records import body, observation, order, patient


@pytest.fixture
def run(tmp_path):
    def check(*records, options=()):
        source = tmp_path / "in.ndjson"
        source.write_text("".join(f"{json.dumps(r)}\n" for r in records))
        reports = [f"--{kind}={tmp_path / kind}" for kind in ("json", "html", "outcome")]
        audit = f"--audit-log={tmp_path / 'audit.jsonl'}"
        return main(["check", str(source), *reports, audit, *options])

    return check


@pytest.fixture
def audit(tmp_path):
    return lambda: json.loads((tmp_path / "audit.jsonl").read_text().splitlines()[-1])


WRONG_DRUG = order("197361", "warfarin 5 mg")


def test_a_finding_only_fails_the_run_when_asked(run):
    assert run(patient(), WRONG_DRUG) == 0
    assert run(patient(), WRONG_DRUG, options=["--fail-on=high"]) == 1
    assert run(patient(), options=["--fail-on=high"]) == 0


def test_medium_findings_do_not_fail_a_high_threshold(run):
    mismatch = body("2024-01-01", 102.5, 184.5, 20.8)
    assert run(patient(), *mismatch, options=["--fail-on=high"]) == 0
    assert run(patient(), *mismatch, options=["--fail-on=medium"]) == 1


def test_input_that_cannot_be_read_is_never_called_clean(run, tmp_path, capsys):
    assert run({"resourceType": "Observation"}) == 2
    assert "INCOMPLETE" in capsys.readouterr().out
    assert "incomplete" in (tmp_path / "html").read_text()


def test_a_different_version_of_a_record_is_reported(run, audit):
    assert run(patient(), WRONG_DRUG, WRONG_DRUG) == 0
    assert audit()["repeated_records"] == 1
    assert run(patient(), WRONG_DRUG, WRONG_DRUG | {"status": "stopped"}) == 2


def test_an_empty_folder_is_not_clean(tmp_path):
    assert main(["check", str(tmp_path), f"--audit-log={tmp_path / 'a'}"]) == 2


def test_values_stay_out_of_everything_unless_asked(run, tmp_path, capsys):
    slip = observation("2823-3", 47.123, "mmol/L")
    secrets = ("47.123", "warfarin 5 mg")
    run(patient(), slip, WRONG_DRUG)
    written = [path.read_text() for path in tmp_path.iterdir() if path.name != "in.ndjson"]
    for text in (*written, "".join(capsys.readouterr())):
        assert not any(secret in text for secret in secrets)
    run(patient(), slip, WRONG_DRUG, options=["--show-values"])
    for kind in ("json", "html", "outcome"):
        assert all(secret in (tmp_path / kind).read_text() for secret in secrets)


def test_the_audit_log_grows_and_holds_no_record_ids(run, audit, tmp_path):
    run(patient(), WRONG_DRUG)
    run(patient(), WRONG_DRUG, options=["--skip-rule=drug-name-mismatch"])
    assert len((tmp_path / "audit.jsonl").read_text().splitlines()) == 2
    entry = audit()
    assert entry["settings"]["skipped_rules"] == ["drug-name-mismatch"]
    assert entry["records"] == {"MedicationRequest": 1, "Patient": 1}
    assert WRONG_DRUG["id"] not in json.dumps(entry)


def test_reports_can_only_be_read_by_their_owner(run, tmp_path):
    run(patient(), WRONG_DRUG)
    for name in ("json", "html", "outcome", "audit.jsonl"):
        assert stat.S_IMODE((tmp_path / name).stat().st_mode) == 0o600


def test_ids_cannot_inject_html_or_fhirpath(run, tmp_path):
    run(patient(), WRONG_DRUG | {"id": "<script>'x"})
    assert "<script>" not in (tmp_path / "html").read_text()
    outcome = json.loads((tmp_path / "outcome").read_text())
    assert outcome["issue"][0]["expression"] == [
        r"MedicationRequest.where(id = '<script>\'x').medicationCodeableConcept"
    ]


def test_a_failing_rule_is_reported_and_others_still_run(run, monkeypatch, audit):
    original = engine._apply

    def sabotage(rule, check, subject, patient_id, result):
        def broken(_):
            raise ValueError("secret value")

        chosen = broken if rule.id == "lab-tenfold" else check
        return original(rule, chosen, subject, patient_id, result)

    monkeypatch.setattr(engine, "_apply", sabotage)
    assert run(patient(), WRONG_DRUG) == 2
    assert audit()["rule_failures"] == {"lab-tenfold": 1}
    assert audit()["findings"] == {"drug-name-mismatch": 1}


def test_an_unknown_rule_is_an_error(run, capsys):
    assert run(patient(), options=["--skip-rule=typo"]) == 2
    assert "unknown rule" in capsys.readouterr().err
