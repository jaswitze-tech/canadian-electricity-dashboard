# Verification record

Checked 8 December 2026 UTC against the frozen January 2016–September 2026 public-data snapshot.

| Layer | Status | Evidence |
| --- | --- | --- |
| Source normalization and SQL analysis | Passed | Nine tests in `tests/test_pipeline.py` |
| Reporting input/model integration | Passed | Seven tests in `tests/test_powerbi_contract.py` |
| Reproducibility | Automated | GitHub Actions rebuilds Python outputs and Power BI definitions, then checks the working tree |
| PBIR structural schemas | Passed locally | `python tools/validate_powerbi.py` checks Microsoft's report schemas; model relationships checked structurally |
| Web dashboard | Checked in browser | Alberta/Saskatchewan filters, date validation, incomplete prior-year coverage, reset and 12-row CSV export |
| Dashboard screenshot | Captured | `docs/dashboard-preview.jpg`, default Alberta reporting period |
| Power BI Desktop load and refresh | Not tested | Requires native Desktop validation |
| DAX / Power Query execution | Not tested | Independent KPI checks establish reference values but do not execute either language |
| Power BI visual rendering | Not tested | No Power BI screenshot or PBIX release is claimed |

## Repeat the offline checks

```bash
python src/pipeline.py
python -m unittest discover -s tests -v
python tools/build_powerbi.py
git diff --exit-code -- data/processed docs/index.html powerbi
```

The diff check applies to a clean Git checkout. Expected result: 16 passing tests and no generated-file changes. The GitHub badge links to current remote results, which are the authoritative status for each commit.

For optional schema validation, install `jsonschema` and run `python tools/validate_powerbi.py`. The first run downloads Microsoft's published schemas. This validates JSON structure, not the native Power BI execution engine.

## What the seven additional tests cover

- Every declared CSV source column exists, with parseable dates and numeric types.
- Monthly and fuel-level observation keys are unique.
- All fact rows match the model's geography and calendar coverage.
- Every visual's column/measure reference resolves to a defined model field.
- Report, project and semantic-model paths exist.
- The source snapshot matches its provenance hash and published totals match exports.
- The reference period yields the expected volume, share, year-over-year and percentage-point values.

Use the final acceptance checks in [POWER_BI.md](POWER_BI.md) before marking native Desktop validation complete.
