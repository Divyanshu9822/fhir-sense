import gzip
import json

from fhir_sense.fhir import link_target, patient_of
from fhir_sense.reader import Problem, find_files, read_file
from records import patient, record


def read(path):
    items = read_file(path)
    return [item if isinstance(item, Problem) else item.record for item in items]


def test_reads_ndjson_plain_and_compressed(tmp_path):
    line = json.dumps(patient()).encode() + b"\n\n"
    (tmp_path / "a.ndjson").write_bytes(line)
    (tmp_path / "b.ndjson.gz").write_bytes(gzip.compress(line))
    assert [len(read(path)) for path in find_files([tmp_path])] == [1, 1]


def test_reads_every_record_in_a_bundle(tmp_path):
    path = tmp_path / "bundle.json"
    entries = [{"resource": patient(id=name)} for name in "ab"]
    path.write_text(json.dumps({"resourceType": "Bundle", "entry": entries}, indent=2))
    assert [item["id"] for item in read(path)] == ["a", "b"]


def test_follows_temporary_addresses_inside_a_bundle(tmp_path):
    path = tmp_path / "bundle.json"
    address = "urn:uuid:00000000-0000-4000-8000-000000000001"
    weight = record("Observation", subject={"reference": address})
    nameless = {"resourceType": "Condition", "subject": {"reference": address}}
    entries = [
        {"fullUrl": address, "resource": patient()},
        {"resource": weight},
        {"fullUrl": "urn:uuid:c1", "resource": nameless},
    ]
    path.write_text(json.dumps({"resourceType": "Bundle", "entry": entries}))
    found = read(path)
    assert [patient_of(item) for item in found] == ["p1", "p1", "p1"]
    assert found[2]["id"] == "c1"


def test_reports_bad_lines_and_keeps_going(tmp_path):
    path = tmp_path / "a.ndjson"
    good = json.dumps(patient())
    path.write_text(f'{{"broken\n[]\n{{"resourceType": "Condition"}}\n{good}\n')
    *problems, kept = read(path)
    assert [problem.line for problem in problems] == [1, 2, 3]
    assert kept["id"] == "p1"


def test_reports_a_damaged_archive(tmp_path):
    path = tmp_path / "a.ndjson.gz"
    path.write_bytes(gzip.compress(json.dumps(patient()).encode())[:-12])
    assert any(isinstance(item, Problem) for item in read(path))


def test_skips_bookkeeping_files(tmp_path):
    path = tmp_path / "parameters.json"
    path.write_text('{"resourceType": "Parameters"}')
    assert read(path) == []


def test_understands_every_kind_of_link():
    for reference in (
        "Patient/p1",
        "urn:uuid:p1",
        "https://example.org/fhir/Patient/p1",
        "Patient/p1/_history/2",
    ):
        assert link_target({"reference": reference}) == "p1"
