# FHIR Sense

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](pyproject.toml)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue)](LICENSE)

**Looks for health records that follow the HL7® FHIR® standard but probably aren't right.**

![A potassium of 41 is valid FHIR, but FHIR Sense says it looks unrealistic because it is about ten times too high.](docs/images/overview.svg)

The HL7 validator checks that a record follows the format. A potassium of 41 passes, because 41 is a number and mmol/L is a real unit. But a typical result is around 4, so it's very likely a slipped decimal point. FHIR Sense looks for that kind of mistake by comparing records with each other and with a little medical common sense.

It's for people who build or test FHIR software: checking test data, an export or a mapping before anyone relies on it. It runs on your own machine, makes no network calls and never changes your data.

> A personal project, built and tested on fictional patients. Not for patient care. See the [disclaimer](#disclaimer).
>
> HL7 and FHIR are registered trademarks of Health Level Seven International. Their use here does not constitute endorsement by HL7. This is an independent personal project and is not affiliated with HL7.

## Try it

You need [uv](https://docs.astral.sh/uv/), which also fetches Python if you don't have 3.11 or newer. Clone the repository, then:

```
uv sync
uv run fhir-sense check examples/ana.ndjson
```

```
Checked 9 records from 1 patients.

HIGH         1  Drug code and text name different medicines (drug-name-mismatch)
                MedicationRequest/order-1
HIGH         1  Lab result ten times too high or low (lab-tenfold)
                Observation/potassium-4
HIGH         1  Lab unit off by a factor of 1,000 (lab-unit-scale)
                Observation/hemoglobin-1
HIGH         1  "No known allergy" beside a real allergy (no-known-allergy-conflict)
                AllergyIntolerance/allergy-1, AllergyIntolerance/allergy-2
```

Point it at a file or a folder. It reads NDJSON (what FHIR bulk export gives you), single records and Bundles, gzipped or not.

## Options

| `fhir-sense check` | |
|---|---|
| `--html FILE` | write a page you can click through |
| `--json FILE`, `--sarif FILE`, `--outcome FILE` | write JSON, SARIF or a FHIR OperationOutcome |
| `--fail-on high` | exit with 1 for findings this severe: `high`, `medium`, `low` or `never` (the default) |
| `--skip-rule ID` | leave out a rule |
| `--as-of 2026-12-01` | check an old export as if it were that day |
| `--show-values` | include patient values in the reports |
| `--workers N` | how many processes to use |
| `--audit-log FILE` | where to record each run |

The exit code is 0 when the check finished, 1 when `--fail-on` was reached and 2 when something couldn't be checked. More on [how it behaves](docs/behaviour.md).

## What it looks for

| Rule | Finds |
|---|---|
| `lab-name-mismatch` | A potassium code on a result called "Albumin" |
| `drug-name-mismatch` | The drug code and the text name different medicines |
| `dose-text-mismatch` | The dose field says 40 tablets, the text says 1 |
| `order-active-and-ended` | One prescription, both active and stopped |
| `no-known-allergy-conflict` | "No known allergy" next to an allergy |
| `lab-tenfold` | A lab result with a slipped decimal point |
| `lab-unit-scale` | Hemoglobin in mg/dL instead of g/dL |
| `lab-unit-kind` | Potassium in g/dL, which is not a unit potassium can have |
| `part-larger-than-total` | HDL cholesterol above total cholesterol |
| `diastolic-above-systolic` | Blood pressure of 78 over 124 |
| `final-without-result` | A finished result that says "pending" |
| `blood-group-changed` | Group A last year, group O today |
| `weight-in-pounds` | Pounds saved as kilograms |
| `weight-decimal` | A weight of 9.5 kg for someone who weighs 95 |
| `height-weight-swapped` | Height and weight in each other's fields |
| `adult-height-jump` | An adult who is 30 cm shorter for one visit |
| `bmi-mismatch` | A BMI that doesn't follow from height and weight |
| `condition-sex-conflict` | Pregnancy in a patient whose birth sex is male |
| `duplicate-patient` | One person registered twice |
| `duplicate-result` | The same result stored twice |
| `duplicate-problem` | The same active problem on the problem list twice |
| `event-before-birth` | A result or order from before the patient was born |
| `order-after-death` | A prescription written after the patient died |
| `issued-before-collected` | A result issued before the sample was taken |
| `overlapping-hospital-stays` | A patient in two hospitals at the same time |
| `future-date` | A result from next year |

It leaves out most of what the HL7 validator already reports, such as missing units or a resolved problem marked active.

Each rule has a file in [`src/fhir_sense/evidence`](src/fhir_sense/evidence) with its source, how it decides, and when it can be wrong.

## In a GitHub workflow

The repository has an [`action.yml`](action.yml) that runs the check and writes a SARIF report. It isn't published on the GitHub Marketplace, and there is no package on PyPI.

If you try it, use fictional data only. Job logs and reports contain record ids, and GitHub is not the place for real patient records.

## How well it works

I test it with [fhir-sense-bench](https://github.com/Divyanshu9822/fhir-sense-bench), which hides known mistakes in fictional patients.

| Fictional data | Mistakes found | Believable records wrongly flagged |
|---|---|---|
| 25 kinds of mistakes | 216 of 250 | 0 of 250 |
| 10 kinds that 0.1 missed completely | 68 of 100 | 0 of 100 |
| 8 kinds I hadn't seen | 0 of 80 | 0 of 80 |

These are the results of version 0.2, on patients made for this test. The rules were finished before I scored it.

Three of the 25 kinds and three of the 10 have no rule here, which accounts for 60 of the misses. The last row is the important one: it only finds what it has a rule for. An empty report doesn't mean the data is right.

I wrote both the tool and the test, and neither has been tried on real patient records.

On an M-series laptop, 1.5 million records (1.6 GB) take about 22 seconds and 770 MB of memory with four processes. `--workers 1` needs about 230 MB and 35 seconds.

## Contributing

The most useful reports are records it flags that are fine, and mistakes it misses. Use a made-up record, and **never real patient data**.

[CONTRIBUTING.md](CONTRIBUTING.md) explains how the code is laid out and how to add a rule.

## Disclaimer

This is a personal project, made in my own time to learn and to share. It isn't a product, and it has no connection to any employer, hospital, vendor or standards body.

- **Not for patient care.** It points at records that a person should look at, and it can be wrong or miss things. It isn't a medical device, and no clinician or regulator has reviewed it. Don't use it to diagnose, treat or make any decision about a patient.
- **Real patient data is your responsibility.** Follow the privacy law and policies that apply to you, such as HIPAA or GDPR. Using this tool doesn't make anyone compliant with them.
- **No warranty.** It comes "as is", and I accept no liability for how it is used, as set out in sections 7 and 8 of the [license](LICENSE).

## License

Apache 2.0 for the code. It uses RxNorm, LOINC and SNOMED CT, which keep their own terms. See [NOTICE](NOTICE).
