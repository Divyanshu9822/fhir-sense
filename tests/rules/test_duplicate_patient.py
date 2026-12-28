from fhir_sense.people import person_from
from fhir_sense.rules.duplicate_patient import check
from records import record


def person(record_id, given="Maria", phone="555-0100", birth_date="1980-05-01"):
    return person_from(
        record(
            "Patient",
            id=record_id,
            name=[{"family": "Sample", "given": [given]}],
            birthDate=birth_date,
            telecom=[{"system": "phone", "value": phone}],
        )
    )


def test_flags_the_same_person_twice():
    (match,) = check([person("a"), person("b", given="MARIA", phone="5550100")])
    assert match.records == ("Patient/a", "Patient/b")


def test_ignores_twins():
    assert not list(check([person("a"), person("b", given="Elena")]))


def test_ignores_namesakes_without_a_shared_contact():
    assert not list(check([person("a"), person("b", phone="555-0199")]))


def test_people_without_enough_facts_are_left_out():
    assert person("a", birth_date="1980") is None
