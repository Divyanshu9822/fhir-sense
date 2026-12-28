"""Unpacks Bundles, whose records may point to each other by temporary addresses."""

from typing import Any

from fhir_sense.fhir import Record, as_dicts, as_text


def resources_in(bundle: Record) -> list[Any]:
    entries = [entry for entry in as_dicts(bundle.get("entry")) if "resource" in entry]
    addresses: dict[str, str] = {}
    for entry in entries:
        resource, address = entry["resource"], as_text(entry.get("fullUrl"))
        if isinstance(resource, dict) and address:
            resource.setdefault("id", address.replace(":", "/").rsplit("/", 1)[-1])
            addresses[address] = f"{resource.get('resourceType')}/{resource['id']}"
    return [_resolve(entry["resource"], addresses) for entry in entries]


def _resolve(value: Any, addresses: dict[str, str]) -> Any:
    if isinstance(value, dict):
        resolved = {key: _resolve(child, addresses) for key, child in value.items()}
        link = resolved.get("reference")
        if isinstance(link, str) and link in addresses:
            resolved["reference"] = addresses[link]
        return resolved
    if isinstance(value, list):
        return [_resolve(child, addresses) for child in value]
    return value
