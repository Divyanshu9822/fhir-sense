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
CONCENTRATION = re.compile(r"^([dcmunpf]?)(g|mol|eq)/([dcmunpf]?)L$")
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


def _concentration(unit: str) -> tuple[str, float] | None:
    match = CONCENTRATION.match(unit)
    if not match:
        return None
    prefix, amount, volume = match.groups()
    return AMOUNTS[amount], PREFIXES[prefix] / PREFIXES[volume]
