"""Reads FHIR records from NDJSON, JSON and Bundles without loading a whole export at once."""

import gzip
import hashlib
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

import orjson

from fhir_sense.bundle import resources_in
from fhir_sense.fhir import Record, as_dict, as_text

NOT_CLINICAL = {"Parameters", "OperationOutcome"}
SUFFIXES = (".ndjson", ".jsonl", ".json", ".ndjson.gz", ".jsonl.gz", ".json.gz")


@dataclass(frozen=True)
class Place:
    path: Path
    line: int


@dataclass(frozen=True)
class Problem:
    """Something that could not be checked. It names the place, never the content."""

    path: Path
    line: int
    reason: str

    @property
    def file(self) -> str:
        return self.path.name


@dataclass(frozen=True, slots=True)
class Entry:
    record: Record
    source: bytes
    line: int


Item = Entry | Problem


@dataclass(frozen=True)
class InputFile:
    name: str
    size: int
    sha256: str


def find_files(paths: Iterable[Path]) -> list[Path]:
    found: set[Path] = set()
    for path in paths:
        if path.is_dir():
            found |= {p for p in path.rglob("*") if p.is_file() and p.name.endswith(SUFFIXES)}
        elif path.is_file():
            found.add(path)
        else:
            raise FileNotFoundError(f"No such file or folder: {path}")
    return sorted(found)


def fingerprint(path: Path) -> InputFile:
    with path.open("rb") as content:
        digest = hashlib.file_digest(content, "sha256").hexdigest()
    return InputFile(path.name, path.stat().st_size, digest)


def read_file(path: Path) -> Iterator[Item]:
    parts = _lines(path) if ".json" not in path.suffixes else _whole(path)
    try:
        for line, content in parts:
            yield from _items(content, path, line)
    except (OSError, EOFError) as error:
        yield Problem(path, 0, f"could not be read: {type(error).__name__}")


def _lines(path: Path) -> Iterator[tuple[int, bytes]]:
    with _open(path) as content:
        for number, line in enumerate(content, 1):
            if line.strip():
                yield number, line


def _whole(path: Path) -> Iterator[tuple[int, bytes]]:
    with _open(path) as content:
        yield 1, content.read()


def _open(path: Path):
    return gzip.open(path, "rb") if path.suffix == ".gz" else path.open("rb")


def _items(content: bytes, path: Path, line: int) -> Iterator[Item]:
    """Exports carry bookkeeping files beside the records. Those are not checked."""
    try:
        value = orjson.loads(content)
    except (ValueError, RecursionError):
        yield Problem(path, line, "is not valid JSON")
        return
    kind = as_text(as_dict(value).get("resourceType"))
    if kind == "Bundle":
        for resource in resources_in(value):
            yield _item(resource, orjson.dumps(resource), path, line)
    elif kind not in NOT_CLINICAL:
        yield _item(value, content, path, line)


def _item(value: object, source: bytes, path: Path, line: int) -> Item:
    if not isinstance(value, dict) or not isinstance(value.get("resourceType"), str):
        return Problem(path, line, "is not a FHIR record")
    if not isinstance(value.get("id"), str):
        return Problem(path, line, f"{value['resourceType']} has no id")
    return Entry(value, source, line)
