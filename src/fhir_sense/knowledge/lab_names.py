import re
from functools import cache
from importlib.resources import files

import yaml

# LOINC puts what is measured first, then the kind of quantity, sample and method.
AFTER_THE_TEST = re.compile(r"\s*\[|\s+(?:in|of|by)\s+(?!ldl|hdl|vldl)")
RATIO = re.compile(r"\bratio\b|\bindex\b")


@cache
def _groups() -> dict[str, str]:
    path = files("fhir_sense.knowledge") / "data" / "lab_names.yaml"
    tests = yaml.safe_load(path.read_text(encoding="utf-8"))["tests"]
    return {str(name): test["group"] for test in tests for name in test["names"]}


def group_of(text: str) -> str | None:
    """The test a name stands for, or None when it is not certain."""
    name = text.casefold().strip()
    if RATIO.search(name):
        return None
    return _groups().get(AFTER_THE_TEST.split(name, maxsplit=1)[0].strip(" ,:"))
