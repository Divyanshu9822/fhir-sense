# How fhir-sense behaves

Run the HL7 validator first. fhir-sense assumes the records already follow the HL7® FHIR® standard and doesn't repeat those checks.

```mermaid
flowchart LR
    A[FHIR files] --> B[Reader]
    B --> C[(Temporary<br>database)]
    C -->|one patient<br>at a time| D[Rules]
    D --> E[Reports]
    D --> F[Audit log]
    B -.->|unreadable lines| E
```

## A finding is a question

Every finding means "a person should look at this". The tool can tell that a height, weight and BMI don't fit together. It can't tell what the patient really weighs. That's why it never blocks or edits anything.

Rules compare a value with the patient's own history first, and fall back to fixed limits only when there isn't enough history. The limits are wide on purpose, so a very sick patient isn't mistaken for a typing error.

## Large exports

Records go into a temporary database on disk, and rules see one patient at a time. Memory therefore grows slowly: three times the data needed about 20% more. Allow free disk space of about the same size as the uncompressed input.

Above 50,000 records the patients are shared between up to four processes. The report is the same however many are used. A single huge Bundle is the exception, because the whole file has to be read into memory first. Use NDJSON for big exports.

## Old exports

The `future-date` rule needs to know today's date. Pass `--as-of 2026-12-01` to check an export as if it were that day. The same files then give the same result next year.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | The check finished |
| 1 | It found something at or above `--fail-on` |
| 2 | Something couldn't be checked |

By default findings don't fail the run. Use `--fail-on high` in a pipeline.

Code 2 covers broken lines, an empty folder, two different versions of the same record, or a rule that crashed. The other records are still checked and reported, but the run is marked incomplete so that no one mistakes it for a clean one.

## Patient data

Reports list record ids, and leave out names and values unless you pass `--show-values`. Ids can still identify a patient, so treat reports like any other patient data. They are written so that only your user can read them.

While it runs, the tool keeps the records in a temporary folder that only your user can open, and deletes it at the end. If the process is killed, that folder may be left behind in your system's temp directory. Its name starts with `fhir-sense-`.

## The audit log

Each run adds one line to `fhir-sense-audit.jsonl`:

- when it ran and with which version
- the version of every rule, and a fingerprint of the code and tables
- the name, size and SHA-256 of each input file
- the settings, including any rules that were skipped
- how many records were read, how many findings each rule had, and what couldn't be checked
- the SHA-256 of each report

It holds no record ids or patient values. Input file names are kept as they are, so avoid patient names in them.

A log like this can support the audit controls HIPAA asks organisations to have. Using the tool doesn't make anyone compliant.

## What it can't catch

- A wrong value that looks normal. If someone types 82 instead of 72, nothing in the record gives it away.
- A first weight or lab result with nothing to compare it to, unless it is far outside the usual range.
- Anything written in a language other than English.
- Drug abbreviations such as HCTZ, and brands no longer sold in the US.

All testing so far used made-up patients. Real hospital data is messier, so expect more false alarms there. No clinician has reviewed the rules or the limits.

The papers in the evidence files show that a kind of mistake happens. Their authors haven't reviewed the rules, and the exact limits are mine unless a file says otherwise.
