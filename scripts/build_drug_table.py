"""Builds the drug name table from the RxNorm Current Prescribable Content.

The National Library of Medicine publishes that file without licence restrictions:
https://www.nlm.nih.gov/research/umls/rxnorm/docs/prescribe.html
"""

import argparse
import gzip
import hashlib
import json
import zipfile
from collections import defaultdict
from pathlib import Path

DRUGS = {"SCD", "SBD", "GPCK", "BPCK", "SCDC", "SBDC", "SCDF", "SBDF", "SCDG", "SBDG"}
NAMES = {"IN", "PIN", "MIN", "BN"}
LEADS_TO_INGREDIENT = {
    "consists_of",
    "contains",
    "has_ingredient",
    "has_ingredients",
    "has_part",
    "form_of",
    "tradename_of",
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path, help="RxNorm_full_prescribe_MMDDYYYY.zip")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    with zipfile.ZipFile(args.release) as release:
        kinds, names = _read_names(release)
        links = _read_links(release, kinds)
        readme = next(name for name in release.namelist() if name.startswith("Readme"))

    ingredients = {code: _ingredients(code, kinds, links) for code in kinds}
    table = {
        "source": "RxNorm Current Prescribable Content, U.S. National Library of Medicine",
        "release": readme.removesuffix(".txt").rsplit("_", 1)[1],
        "sha256": hashlib.sha256(args.release.read_bytes()).hexdigest(),
        "codes": {code: sorted(found) for code, found in sorted(ingredients.items()) if found},
        "names": _names_to_ingredients(names, ingredients),
    }
    content = json.dumps(table, separators=(",", ":")).encode()
    args.output.write_bytes(gzip.compress(content, mtime=0))
    print(f"{len(table['codes'])} codes, {len(table['names'])} names, {args.output}")


def _read_names(release: zipfile.ZipFile) -> tuple[dict[str, str], dict[str, set[str]]]:
    kinds: dict[str, str] = {}
    names: dict[str, set[str]] = defaultdict(set)
    synonyms: dict[str, set[str]] = defaultdict(set)
    with release.open("rrf/RXNCONSO.RRF") as rows:
        for row in rows:
            fields = row.decode().split("|")
            code, source, kind, text = fields[0], fields[11], fields[12], fields[14]
            if source != "RXNORM":
                continue
            if kind in DRUGS | NAMES:
                kinds[code] = kind
            if kind in NAMES:
                names[code].add(text)
            elif kind == "SY":
                synonyms[code].add(text)
    for code in names:
        names[code] |= synonyms[code]
    return kinds, names


def _read_links(release: zipfile.ZipFile, kinds: dict[str, str]) -> dict[str, set[str]]:
    links: dict[str, set[str]] = defaultdict(set)
    with release.open("rrf/RXNREL.RRF") as rows:
        for row in rows:
            fields = row.decode().split("|")
            target, source, relation = fields[0], fields[4], fields[7]
            if relation in LEADS_TO_INGREDIENT and source in kinds and target in kinds:
                links[source].add(target)
    return links


def _ingredients(code: str, kinds: dict[str, str], links: dict[str, set[str]]) -> set[str]:
    found, waiting, seen = set(), [code], set()
    while waiting:
        current = waiting.pop()
        if current in seen:
            continue
        seen.add(current)
        if kinds[current] == "IN":
            found.add(current)
        else:
            waiting.extend(links[current])
    return found


def _names_to_ingredients(
    names: dict[str, set[str]], ingredients: dict[str, set[str]]
) -> dict[str, list[str]]:
    table: dict[str, set[str]] = defaultdict(set)
    for code, texts in names.items():
        for text in texts:
            table[text.lower()] |= ingredients[code]
    return {name: sorted(codes) for name, codes in sorted(table.items()) if codes}


if __name__ == "__main__":
    main()
