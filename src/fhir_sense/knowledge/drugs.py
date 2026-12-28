"""Which ingredients a drug code or a drug name stands for, from RxNorm."""

import gzip
import json
import re
from functools import cache
from importlib.resources import files

WORD = re.compile(r"[a-z0-9]+(?:[-'][a-z0-9]+)*")
LONGEST_NAME = 6


@cache
def _table() -> dict:
    path = files("fhir_sense.knowledge") / "data" / "drugs.json.gz"
    return json.loads(gzip.decompress(path.read_bytes()))


@cache
def _names() -> dict[tuple[str, ...], frozenset[str]]:
    names = {tuple(WORD.findall(name)): codes for name, codes in _table()["names"].items()}
    return {words: frozenset(codes) for words, codes in names.items() if words}


def ingredients_of_code(code: str) -> frozenset[str]:
    return frozenset(_table()["codes"].get(code, ()))


def ingredients_in_text(text: str) -> frozenset[str]:
    """Every ingredient the text names, by generic or brand name. Longer names win."""
    words = tuple(WORD.findall(text.lower()))
    found: set[str] = set()
    start = 0
    while start < len(words):
        for end in range(min(len(words), start + LONGEST_NAME), start, -1):
            if codes := _names().get(words[start:end]):
                found |= codes
                start = end
                break
        else:
            start += 1
    return frozenset(found)
