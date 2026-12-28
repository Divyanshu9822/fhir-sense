import json
from pathlib import Path

from fhir_sense.cli import main

EXAMPLE = "examples/ana.ndjson"


def sarif_for(tmp_path, *options):
    report = tmp_path / "report.sarif"
    log = tmp_path / "audit.jsonl"
    main(["check", *options, "--sarif", str(report), "--audit-log", str(log)])
    return json.loads(report.read_text())["runs"][0]


def test_points_at_the_line_of_the_record(tmp_path):
    lines = Path(EXAMPLE).read_text().splitlines()
    for finding in sarif_for(tmp_path, EXAMPLE)["results"]:
        (location,) = finding["locations"]
        place = location["physicalLocation"]
        record = json.loads(lines[place["region"]["startLine"] - 1])
        name = location["logicalLocations"][0]["fullyQualifiedName"]
        assert place["artifactLocation"]["uri"] == EXAMPLE
        assert name == f"{record['resourceType']}/{record['id']}"


def test_leaves_values_out_unless_asked(tmp_path):
    hidden, shown = (
        json.dumps(sarif_for(tmp_path, EXAMPLE, *options)["results"])
        for options in ([], ["--show-values"])
    )
    assert "mmol/L" not in hidden
    assert "mmol/L" in shown


def test_never_reveals_folders_outside_the_working_folder(tmp_path):
    broken = tmp_path / "my folder.ndjson"
    broken.write_text("{\n")
    run = sarif_for(tmp_path, str(broken))
    assert not run["invocations"][0]["executionSuccessful"]
    assert "my%20folder.ndjson" in json.dumps(run)
    assert str(tmp_path) not in json.dumps(run)
