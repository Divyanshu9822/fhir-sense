from fhir_sense.body import BodyVisit
from fhir_sense.fhir import name_of, quantity
from fhir_sense.findings import Match


def body_match(visit: BodyVisit, message: str, *kinds: str) -> Match:
    records = {kind: visit.records[kind] for kind in kinds}
    details = {}
    for kind, record in visit.records.items():
        value, unit = quantity(record["valueQuantity"])
        details[kind] = f"{value:g} {unit}"
    return Match(tuple(map(name_of, records.values())), message, details, path="valueQuantity")
