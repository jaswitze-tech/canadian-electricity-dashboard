# Case study: Canadian electricity generation

## The reporting question

An analyst comparing regions needs totals, generation mix and a fair prior-period comparison. Raw monthly tables contain producer subclasses and overlapping fuel categories, so a straightforward sum can overstate generation.

This project uses a frozen Statistics Canada extract to build a reproducible reporting dataset for four provinces and a separate national benchmark.

## Decisions behind the analysis

| Decision | Implementation | Why it matters |
| --- | --- | --- |
| Define one observation grain | Month × geography × generation category; total producer classes only | Avoids adding producer subclasses to their parent total |
| Select non-overlapping categories | Retain the combustible parent category; exclude its subcategories | Prevents counting the same generation twice |
| Preserve the published denominator | Use the official total for generation shares | Keeps percentages traceable to the source |
| Compare matching periods | SQL joins each month to the same month one year earlier | Preserves seasonal context and exposes missing prior coverage |
| Weight period shares correctly | Divide summed wind + solar by summed total generation | Avoids giving a small-generation month the same weight as a large one |
| Preserve uncertain values | Keep suppressed/unavailable values null | Distinguishes missing data from a genuine zero |
| Reconcile rather than repair | Flag component/total differences above 10 MWh | Makes discrepancies visible without inventing corrected values |

## What changed over the latest 12 months?

Period: October 2025–September 2026, compared with October 2024–September 2025.

| Metric | Alberta | Saskatchewan |
| --- | ---: | ---: |
| Generation | 85.27 TWh | 26.26 TWh |
| Generation change | −0.40% | +5.20% |
| Wind + solar share | 23.57% | 10.00% |
| Prior-period wind + solar share | 20.58% | 10.88% |
| Share change | +2.99 percentage points | −0.88 percentage points |

Alberta's total generation was nearly unchanged while its wind-and-solar share increased. Saskatchewan's total generation rose while its wind-and-solar share declined. These observations show why a volume KPI and a mix KPI should be reviewed together. The dataset does not explain the causes.

## A quality issue worth investigating

August 2026 British Columbia components sum to 6,624,831 MWh, while the published total is 6,627,220 MWh: a difference of 2,389 MWh. The same difference appears in the national record. March 2022 Ontario and Canada also have −300 MWh residuals.

The pipeline retains these values and exports the flags to `data_quality.csv`. A follow-up would check source revisions and metadata before interpreting or correcting the mismatch. A flag is a review signal, not proof that the official total is wrong.

## Deliverables and verification

- Python normalization, validation and repeatable CSV exports.
- SQLite views for monthly metrics, year-over-year comparisons and reconciliation.
- A public interactive dashboard with filters, explanatory findings and CSV export.
- An editable Power BI report and semantic model with documented setup and validation limits.
- Sixteen analysis and reporting tests covering missing values, duplicates, units, totals, SQL joins, reconciliation, CSV/model compatibility, visual references, source integrity and reference KPIs.
- GitHub Actions checks rebuilding the analysis and checking committed outputs on Python 3.10 and 3.13.

The web dashboard's filters, invalid-date handling, reset and CSV export were checked in a browser. Power BI Desktop refresh and visual rendering remain the next validation step.

## What I would extend next

1. Review the flagged records against a newer official release and document any revisions.
2. Complete Power BI Desktop refresh and visual review.
3. Add explicit coverage indicators if the scope expands to regions with unavailable values.
4. Evaluate a separate demand or price dataset before attempting a broader business interpretation.

Developed by Jasmine Switzer with AI assistance. See the main README for source attribution and limitations.

