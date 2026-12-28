# fhir-sense

fhir-sense finds health records that are valid FHIR but can't be right.

The official FHIR validator checks that a record follows the format. A potassium of 41 passes, because 41 is a number and mmol/L is a real unit. It is also ten times too high for anyone to survive. fhir-sense catches that kind of mistake by comparing records with each other and with a little medical common sense.

It runs on your own machine, makes no network calls and never changes your data.

> Built and tested on fictional patients only. Not for patient care.

## Try it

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

Point it at a file or a folder. It reads NDJSON (what FHIR bulk export gives you), single records and Bundles, gzipped or not. Add `--html report.html` for a page you can click through, or `--json` and `--outcome` for JSON and a FHIR OperationOutcome.

## What it looks for

| Rule | Finds |
|---|---|
| `drug-name-mismatch` | The drug code and the text name different medicines |
| `dose-text-mismatch` | The dose field says 40 tablets, the text says 1 |
| `order-active-and-ended` | One prescription, both active and stopped |
| `no-known-allergy-conflict` | "No known allergy" next to an allergy |
| `lab-tenfold` | A lab result with a slipped decimal point |
| `lab-unit-scale` | Hemoglobin in mg/dL instead of g/dL |
| `weight-in-pounds` | Pounds saved as kilograms |
| `weight-decimal` | A weight of 9.5 kg for someone who weighs 95 |
| `height-weight-swapped` | Height and weight in each other's fields |
| `bmi-mismatch` | A BMI that doesn't follow from height and weight |
| `condition-sex-conflict` | Pregnancy in a patient whose birth sex is male |
| `duplicate-patient` | One person registered twice |

Each rule has a file in [`src/fhir_sense/evidence`](src/fhir_sense/evidence) with its source, how it decides, and when it can be wrong.

## How well it works

I test it with [fhir-sense-bench](https://github.com/Divyanshu9822/fhir-sense-bench), which hides known mistakes in fictional patients. On the development data it finds 129 of the 130 planted mistakes these rules are meant for. It leaves all 240 believable but unusual records alone.

Take that number with care. I could see that data while writing the rules. A fairer test, on new patients and mistake types I haven't seen, comes before the first release.

On an M-series laptop, 1.4 million records (1.5 GB) take 26 seconds and about 640 MB of memory with four processes. `--workers 1` needs about 240 MB and 40 seconds.

More on [how it behaves](docs/behaviour.md): exit codes, what gets logged, and what it can't catch.

## License

Apache 2.0. Drug names come from RxNorm, courtesy of the U.S. National Library of Medicine. NLM does not endorse this project. See [NOTICE](NOTICE).
