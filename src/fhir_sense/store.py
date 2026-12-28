"""A temporary database that groups records by patient, so memory use stays flat."""

import sqlite3
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import date
from enum import Enum, auto
from itertools import groupby
from operator import itemgetter
from pathlib import Path
from tempfile import TemporaryDirectory
from types import TracebackType

import orjson

from fhir_sense.chart import TYPES_RULES_READ, Chart
from fhir_sense.fhir import Record, patient_of

INSERT = "INSERT OR IGNORE INTO record VALUES (?, ?, ?, ?, ?, ?)"
SELECT_PLACE = "SELECT file, line FROM record WHERE type = ? AND id = ?"
SELECT_CONTENT = "SELECT content FROM record WHERE type = ? AND id = ?"

COUNT_RECORDS = "SELECT count(*) FROM record WHERE patient IS NOT NULL"
COUNT_BY_PATIENT = """
    SELECT patient, count(*) FROM record
    WHERE patient IS NOT NULL GROUP BY patient ORDER BY patient
"""
SELECT_CHARTS = """
    SELECT patient, content FROM record
    WHERE patient BETWEEN ? AND ? ORDER BY patient, type, id
"""


@dataclass(frozen=True)
class Share:
    """A range of patients that one process can check on its own."""

    path: Path
    first: str
    last: str


class Added(Enum):
    NEW = auto()
    REPEATED = auto()
    CONFLICTING = auto()


class Store:
    """Lives in a private folder that is deleted when the run ends."""

    def __init__(self) -> None:
        self._folder = TemporaryDirectory(prefix="fhir-sense-")
        self.path = Path(self._folder.name).resolve() / "records.db"
        self._database = sqlite3.connect(self.path)
        self._database.executescript(
            """
            PRAGMA journal_mode = OFF;
            PRAGMA synchronous = OFF;
            PRAGMA cache_size = -16384;
            CREATE TABLE record (
                patient TEXT, type TEXT, id TEXT, file INTEGER, line INTEGER,
                content BLOB,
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

    def add(self, record: Record, source: bytes, file: int, line: int) -> Added:
        """Keeps the text of a record only when a rule may read it."""
        kind, record_id = record["resourceType"], record["id"]
        content = source if kind in TYPES_RULES_READ else None
        row = (patient_of(record), kind, record_id, file, line, content)
        if self._database.execute(INSERT, row).rowcount:
            return Added.NEW
        (stored,) = self._database.execute(SELECT_CONTENT, (kind, record_id)).fetchone()
        same = stored == content or orjson.loads(stored) == record
        return Added.REPEATED if same else Added.CONFLICTING

    def places(self, names: Iterable[str]) -> Iterator[tuple[str, tuple[int, int]]]:
        """The file number and line of each named record."""
        for name in names:
            yield name, self._database.execute(SELECT_PLACE, name.split("/", 1)).fetchone()

    def index(self) -> None:
        self._database.execute("CREATE INDEX by_patient ON record (patient, type, id)")
        self._database.commit()

    def shares(self, count: int) -> list[Share]:
        """Splits the patients into ranges that hold about the same number of records."""
        total = self._database.execute(COUNT_RECORDS).fetchone()[0]
        shares, first, size = [], None, 0
        for patient_id, records in self._database.execute(COUNT_BY_PATIENT):
            first, size = first or patient_id, size + records
            if size >= total / count:
                shares.append(Share(self.path, first, patient_id))
                first, size = None, 0
        return [*shares, Share(self.path, first, patient_id)] if first else shares


def charts_in(share: Share, as_of: date) -> Iterator[Chart]:
    database = sqlite3.connect(f"{share.path.as_uri()}?mode=ro", uri=True)
    try:
        rows = database.execute(SELECT_CHARTS, (share.first, share.last))
        for patient_id, group in groupby(rows, key=itemgetter(0)):
            yield Chart(patient_id, (orjson.loads(text) for _, text in group if text), as_of)
    finally:
        database.close()
