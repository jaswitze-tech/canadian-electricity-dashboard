# Canadian Electricity Explorer

**Python · SQL / SQLite · Power BI · Data quality · Energy analytics**

[![Analysis checks](https://github.com/jaswitze-tech/canadian-electricity-dashboard/actions/workflows/analysis.yml/badge.svg)](https://github.com/jaswitze-tech/canadian-electricity-dashboard/actions/workflows/analysis.yml)

An original portfolio project exploring how electricity generation and its fuel mix differ across Canadian regions. It turns a public Statistics Canada extract into validated reporting tables, an interactive web dashboard, and an editable Power BI project.

[Open the interactive dashboard](https://jaswitze-tech.github.io/canadian-electricity-dashboard/) · [Read the case study](docs/CASE_STUDY.md) · [Power BI setup](docs/POWER_BI.md) · [Walk through the project](docs/LEARNING_GUIDE.md)

![Web dashboard preview: Alberta generation, prior-year comparison and generation mix](docs/dashboard-preview.jpg)

*Screenshot of the working web dashboard; Power BI Desktop rendering remains unverified.*

## Questions

- How much electricity did each region generate, and how does that compare with the same months a year earlier?
- How much of reported generation came from wind and solar?
- Do reported fuel components reconcile to the published total?

## Findings: October 2025–September 2026

| Geography | Generation (TWh) | Wind + solar share |
| --- | ---: | ---: |
| Alberta | 85.27 | 23.57% |
| Saskatchewan | 26.26 | 10.00% |
| British Columbia | 74.39 | 2.48% |
| Ontario | 173.59 | 9.55% |
| Canada, separate benchmark | 642.12 | 9.01% |

Alberta's wind-and-solar share was higher than the national benchmark during this period. These figures describe generation, not electricity consumption, emissions or the reasons behind changes.

The quality review also identified **four geography-months** where reported fuel components differed from the official total by more than 10 MWh. The largest difference was 2,389 MWh. These source discrepancies are retained and flagged rather than silently corrected. Canada and provincial flags can reflect the same underlying discrepancy; four flags do not imply four independent incidents.

## Reproduce

Python 3.10+; the analysis itself uses only the standard library.

```bash
python src/pipeline.py
python -m unittest discover -s tests -v
```

Open `docs/index.html` in a browser. It works offline, with geography/date filters, matched-period KPIs, fuel-mix charts, a comparison table, and CSV export.

The pipeline reads the bundled compressed source snapshot, validates the grain and units, loads SQLite, runs the SQL views in `sql/analysis.sql`, and exports CSVs plus the standalone dashboard. Generated SQLite databases and the full downloaded table are excluded from version control.

## Automated checks

GitHub Actions rebuilds the analysis from the frozen snapshot, runs 16 analysis and reporting-integration tests and checks that generated reporting files match the committed versions. The workflow covers Python 3.10 and 3.13 and uses read-only repository permissions. It also verifies the Power BI CSV inputs, model links, visual field references, source hash and reference-period KPIs. These offline checks do not execute DAX or Power Query. The status badge above links to the actual runs.

## Power BI deliverable

`powerbi/Electricity.pbip` contains a report and import semantic model, date/geography dimensions, relationships, Power Query CSV imports, and DAX measures for generation, weighted wind/solar share and matched-period year-over-year change. Set the `SourceFolder` parameter before refresh; see the setup guide.

**Validation status:** All 16 Python analysis/reporting tests and Microsoft PBIR JSON-schema checks pass. [See the verification record](docs/VERIFICATION.md). Power BI Desktop loading, DAX execution and refresh have not been tested in this environment. This is an editable PBIP project, not a validated PBIX release.

## Method and scope

- Source: Statistics Canada, [Table 25-10-0015-01](https://doi.org/10.25318/2510001501-eng), electric power generation, monthly.
- Frozen extract: January 2016–September 2026; retrieved 8 December 2026 UTC, table release 30 November 2026.
- Coverage: Canada, Alberta, Saskatchewan, British Columbia and Ontario; total classes of electricity producer only. Selected regions are not a complete provincial total.
- Units: source MWh, displayed GWh or TWh with explicit conversion.
- Published totals are used as denominators. Shares are ratios of sums, not averages of monthly percentages.
- Producer subclasses and overlapping combustible-fuel subcategories are excluded to prevent double counting.
- Combustible includes biomass; it must not be labelled exclusively fossil generation.
- Suppressed/unavailable values remain null. An absent fuel series is not manufactured as zero.
- Prior-year comparisons match calendar months and require complete prior-period coverage.
- No forecasts, causal attribution, carbon estimates, customer data or private academic material are included.

[Data dictionary and quality notes](docs/METHODOLOGY.md). Snapshot hash and attribution: [provenance.json](data/source/provenance.json).

## Repository map

| Folder | Contents |
| --- | --- |
| `src/` | Validation/export pipeline and dashboard template |
| `sql/` | Monthly aggregation, prior-year comparisons and reconciliation |
| `data/source/` | Compressed public-data snapshot and provenance |
| `data/processed/` | CSV inputs for reporting and quality results |
| `powerbi/` | Editable report, semantic model and DAX |
| `docs/` | Interactive dashboard and walkthroughs |
| `tests/` | Analysis integrity tests |

## Attribution and authorship

Portfolio project by **Jasmine Switzer**, developed with AI assistance. It is independent of coursework; no assignment instructions or solutions are published. The walkthrough supports understanding, review and further development of the implementation.

Code is provided under the MIT License. Data is adapted from Statistics Canada and remains subject to the [Statistics Canada Open Licence](https://www.statcan.gc.ca/en/terms-conditions/open-licence). This project is not endorsed by Statistics Canada. Original data may be revised after this snapshot.

