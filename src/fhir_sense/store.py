"""A temporary database that groups records by patient, so memory use stays flat."""

import sqlite3
from collections.abc import Iterator
from enum import Enum, auto
from itertools import groupby
from operator import itemgetter
from pathlib import Path
from tempfile import TemporaryDirectory
from types import TracebackType

import orjson

from fhir_sense.chart import TYPES_RULES_READ, Chart
from fhir_sense.fhir import Record, patient_of

INSERT = "INSERT OR IGNORE INTO record VALUES (?, ?, ?, ?)"
SELECT_CONTENT = "SELECT content FROM record WHERE type = ? AND id = ?"


class Added(Enum):
    NEW = auto()
    REPEATED = auto()
    CONFLICTING = auto()


class Store:
    """Lives in a private folder that is deleted when the run ends."""

    def __init__(self) -> None:
        self._folder = TemporaryDirectory(prefix="fhir-sense-")
        self._database = sqlite3.connect(Path(self._folder.name) / "records.db")
        self._database.executescript(
            """
            PRAGMA journal_mode = OFF;
            PRAGMA synchronous = OFF;
            PRAGMA cache_size = -16384;
            CREATE TABLE record (
                patient TEXT, type TEXT, id TEXT, content BLOB,
                UNIQUE (type, id)
            );
            """
        )

    def __enter__(self) -> "Store":
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        trace: TracebackType | None,
    ) -> None:
        self._database.close()
        self._folder.cleanup()

    def add(self, record: Record, source: bytes) -> Added:
        """Keeps the text of a record only when a rule may read it."""
        kind, record_id = record["resourceType"], record["id"]
        content = source if kind in TYPES_RULES_READ else None
        row = (patient_of(record), kind, record_id, content)
        if self._database.execute(INSERT, row).rowcount:
            return Added.NEW
        (stored,) = self._database.execute(SELECT_CONTENT, (kind, record_id)).fetchone()
        same = stored == content or orjson.loads(stored) == record
        return Added.REPEATED if same else Added.CONFLICTING

    def charts(self) -> Iterator[Chart]:
        self._database.execute("CREATE INDEX by_patient ON record (patient, type, id)")
        rows = self._database.execute(
            "SELECT patient, content FROM record WHERE patient IS NOT NULL "
            "ORDER BY patient, type, id"
        )
        for patient_id, group in groupby(rows, key=itemgetter(0)):
            yield Chart(patient_id, (orjson.loads(text) for _, text in group if text))
