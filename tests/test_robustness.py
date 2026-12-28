"""Real feeds contain odd data. Whatever shape a record has, the rules must not fail."""

import json
from copy import deepcopy
from random import Random

from conftest import AS_OF
from fhir_sense.engine import run
from fhir_sense.rules.registry import all_rules
from records import allergy, body, condition, dosage, observation, order, patient

ODD_VALUES = (None, "", "x", 0, -1, 1e308, True, [], {}, [None], [[]], {"a": 1}, "2024", "é" * 50)


def places_in(value, path=()):
    if isinstance(value, dict | list):
        items = value.items() if isinstance(value, dict) else enumerate(value)
        for key, child in items:
            yield (*path, key)
            yield from places_in(child, (*path, key))


def damage(record, rng):
    damaged = deepcopy(record)
    *parents, last = rng.choice([p for p in places_in(damaged) if p != ("id",)])
    target = damaged
    for key in parents:
        target = target[key]
    target[last] = rng.choice(ODD_VALUES)
    return damaged


def test_damaged_records_never_break_a_rule(tmp_path):
    name = [{"family": "Sample", "given": ["Maria"]}]
    telecom = [{"value": "555-0100"}]
    good = [
        patient(name=name, telecom=telecom, address=[{"line": ["1 Main St"]}]),
        *body("2023-01-01", 70, 170, 24.2),
        *body("2024-01-01", 154, 170, 24.2),
        observation("2823-3", 47, "mmol/L"),
        order(dosageInstruction=dosage("Take 1 tablet", 5, "{tbl}")),
        allergy("716186003"),
        condition("77386006"),
    ]
    rng = Random(1)
    records = []
    for number in range(3000):
        damaged = damage(rng.choice(good), rng)
        records.append(damaged | {"id": f"r{number}"})
    path = tmp_path / "odd.ndjson"
    path.write_text("".join(f"{json.dumps(record)}\n" for record in [*good, *records]))
    result = run([path], all_rules(), AS_OF, workers=1)
    assert result.records.total() > 2500
    assert not result.rule_failures


def test_the_number_of_processes_never_changes_the_result(tmp_path):
    path = tmp_path / "many.ndjson"
    records = []
    for number in range(40):
        owner = f"p{number % 20}-{number}"
        link = {"reference": f"Patient/{owner}"}
        name = [{"family": "Sample", "given": [f"Maria{number % 20}"]}]
        telecom = [{"value": "555-0100"}]
        records.append(patient(id=owner, name=name, telecom=telecom))
        records.append(observation("2823-3", 47, "mmol/L") | {"subject": link})
    path.write_text("".join(f"{json.dumps(record)}\n" for record in records))
    one, three = (run([path], all_rules(), AS_OF, workers=workers) for workers in (1, 3))
    assert one == three
    assert one.patients == 40
    assert len(one.findings) == 60
