# Contributing

**Never paste real patient data, in an issue or in a test.** A made-up record that shows the problem is enough.

## Reporting a wrong or missing result

Include the made-up record, the rule name if there is one, what FHIR Sense said and what you expected.

## How it works

1. `reader.py` reads the files, and `store.py` keeps the records in a temporary database.
2. `engine.py` gives the rules one patient at a time, as a `Chart` from `chart.py`.
3. Each file in `rules/` looks for one kind of mistake.
4. `reports/` writes what was found.

`knowledge/` holds the facts the rules need, such as drug names and units. `evidence/` explains every rule in plain words.

## Adding a rule

1. Write the check in `src/fhir_sense/rules/`. `future_date.py` is a short one to copy.
2. Describe it in `src/fhir_sense/evidence/<rule-id>.yaml`: why it matters, how it decides, when it can be wrong, and a source.
3. Add `tests/rules/test_<rule_id>.py` with both kinds of test: `test_flags...` for real mistakes, and `test_ignores...` for unusual records that are fine.
4. Add a line to the table in the README.

The tests fail if a rule has no source, no exceptions or only one kind of test. When in doubt a rule should stay quiet, because people stop reading a tool that is often wrong.

## Checking your change

```
uv sync
uv run pytest
uv run ruff check .
uv run ruff format .
```

Open a pull request when they pass.
