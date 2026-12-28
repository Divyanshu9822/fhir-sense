"""A temporary database that groups records by patient, so memory use stays flat."""

import json
import sqlite3
from collections.abc import Iterator
from enum import Enum, auto
from itertools import groupby
from operator import itemgetter
from pathlib import Path
from tempfile import TemporaryDirectory
from types import TracebackType

from fhir_sense.chart import Chart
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
            CREATE TABLE record (
                patient TEXT, type TEXT, id TEXT, content TEXT,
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

    def add(self, record: Record) -> Added:
        content = json.dumps(record, sort_keys=True)
        kind, record_id = record["resourceType"], record["id"]
        row = (patient_of(record), kind, record_id, content)
        if self._database.execute(INSERT, row).rowcount:
            return Added.NEW
        (stored,) = self._database.execute(SELECT_CONTENT, (kind, record_id)).fetchone()
        return Added.REPEATED if stored == content else Added.CONFLICTING

    def charts(self) -> Iterator[Chart]:
        self._database.execute("CREATE INDEX by_patient ON record (patient)")
        rows = self._database.execute(
            "SELECT patient, content FROM record WHERE patient IS NOT NULL "
            "ORDER BY patient, type, id"
        )
        for patient_id, group in groupby(rows, key=itemgetter(0)):
            yield Chart(patient_id, (json.loads(content) for _, content in group))
