from collections import defaultdict
from collections.abc import Iterable, Iterator

from fhir_sense.findings import Match
from fhir_sense.people import Person
from fhir_sense.rules.registry import people_rule


@people_rule("duplicate-patient")
def check(people: Iterable[Person]) -> Iterator[Match]:
    alike: dict[tuple, list[Person]] = defaultdict(list)
    for person in people:
        alike[person.name, person.birth_date].append(person)
    for group in alike.values():
        while group:
            first = group.pop()
            same = [p for p in group if p.contacts & first.contacts]
            if same:
                group = [p for p in group if p not in same]
                yield Match(
                    records=tuple(sorted(p.record for p in (first, *same))),
                    message="Two registrations look like the same person.",
                    details={"matching facts": "name, birth date, and an address, phone or email"},
                    path="name",
                )
