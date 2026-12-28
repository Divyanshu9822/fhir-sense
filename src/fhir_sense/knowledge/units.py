"""Converts the UCUM units that lab results and body measurements commonly use."""

import re

PREFIXES = {
    "": 1.0,
    "k": 1e3,
    "d": 1e-1,
    "c": 1e-2,
    "m": 1e-3,
    "u": 1e-6,
    "n": 1e-9,
    "p": 1e-12,
    "f": 1e-15,
}
AMOUNTS = {"g": "mass", "mol": "substance", "eq": "charge"}
CONCENTRATION = re.compile(r"^([dcmunpf]?)(g|mol|eq|Eq)/([dcmunpf]?)[Ll]$")
KINDS = {"mass": "mass per volume", "substance": "amount per volume", "charge": "amount per volume"}
OTHER_KINDS = {
    "share": ("%", "L/L"),
    "volume": ("fL", "um3", "mL", "L"),
    "mass": ("pg", "g", "kg", "[lb_av]"),
    "length": ("cm", "m", "mm", "[in_i]"),
    "temperature": ("Cel", "[degF]"),
    "pressure": ("mm[Hg]",),
    "rate": ("/min",),
    "activity per volume": ("U/L", "[IU]/L", "m[IU]/L", "k[IU]/L", "u[IU]/mL"),
}
KIND_BY_UNIT = {unit: kind for kind, units in OTHER_KINDS.items() for unit in units}
WEIGHTS_IN_KG = {"kg": 1.0, "g": 0.001, "[lb_av]": 0.45359237, "[oz_av]": 0.028349523}
LENGTHS_IN_CM = {"cm": 1.0, "m": 100.0, "mm": 0.1, "[in_i]": 2.54, "[ft_i]": 30.48}


def conversion(unit: str, target: str) -> float | None:
    """The factor that turns a value in one unit into the other, if they measure the same thing."""
    if unit == target:
        return 1.0
    first, second = _concentration(unit), _concentration(target)
    if first and second and first[0] == second[0]:
        return first[1] / second[1]
    return None


def kind_of(unit: str) -> str | None:
    """What a unit measures, or None for units this project does not know."""
    concentration = _concentration(unit)
    return KINDS[concentration[0]] if concentration else KIND_BY_UNIT.get(unit)


def _concentration(unit: str) -> tuple[str, float] | None:
    match = CONCENTRATION.match(unit)
    if not match:
        return None
    prefix, amount, volume = match.groups()
    return AMOUNTS[amount.lower()], PREFIXES[prefix] / PREFIXES[volume]
