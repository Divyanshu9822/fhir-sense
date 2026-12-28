# fhir-sense

A command-line tool that finds FHIR records which are valid but make no sense, such as a drug code that names a different medicine than its text.

It is meant to run after the official FHIR validator, on your own machine, without network access.

**Synthetic data only during development. Not for patient care.**

## Status

Not usable yet. The benchmark it will be tested on comes first, so the rules cannot shape the test.
