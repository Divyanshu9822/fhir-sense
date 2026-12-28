from collections import defaultdict
from collections.abc import Hashable, Iterator

import orjson

from fhir_sense.chart import Chart
from fhir_sense.fhir import Record, as_dict, as_text, instant_of, name_of
from fhir_sense.findings import Match
from fhir_sense.rules.registry import chart_rule

DISTINGUISHING = ("code", "component", "specimen", "bodySite", "method", "device")


@chart_rule("duplicate-result")
def check(chart: Chart) -> Iterator[Match]:
    alike: dict[Hashable, list[Record]] = defaultdict(list)
    for result in chart.of("Observation"):
        if key := _key(result):
            alike[key].append(result)
    for results in alike.values():
        if len(results) > 1:
            yield Match(
                records=tuple(map(name_of, results)),
                message="The same result is stored more than once.",
                details={
                    "test": as_text(as_dict(results[0]["code"]).get("text")),
                    "taken": results[0]["effectiveDateTime"],
                },
                path="effectiveDateTime",
            )


def _key(result: Record) -> Hashable:
    """Results count as the same only when the moment, the test and the value all match."""
    taken = instant_of(result.get("effectiveDateTime"))
    values = {name: value for name, value in result.items() if name.startswith("value")}
    if not taken or not result.get("code") or not (values or result.get("component")):
        return None
    if as_text(result.get("status")) != "final":
        return None
    facts = values | {name: result.get(name) for name in DISTINGUISHING}
    return taken, orjson.dumps(facts, option=orjson.OPT_SORT_KEYS)
