# Understand and explain the project

Start by running the pipeline and opening the dashboard. Change Alberta to Saskatchewan and explain what each chart measures before adding it to an application.

## Follow one value

1. Find September 2026 Alberta's all-generation total in the compressed source CSV: 6,909,693 MWh.
2. Read `normalize` in `src/pipeline.py`: it converts dates/numbers, preserves missing statuses and checks the unique key.
3. Read `monthly_metrics` in `sql/analysis.sql`: CASE expressions pivot generation categories, GROUP BY defines the reporting grain, and a LEFT JOIN matches the exact prior-year month.
4. Find the same row in `data/processed/monthly_metrics.csv`.
5. Set the dashboard to that single month and confirm the displayed unit conversion. One GWh is 1,000 MWh; one TWh is 1,000,000 MWh.

## Interview questions to practise

- Why use a ratio of sums for a 12-month share? Months generate different amounts; averaging their percentages gives every month equal weight.
- Why not add all displayed geographies? Canada already contains the provinces, and only four provinces are selected.
- Why keep source discrepancies? Changing official totals without evidence would conceal a data-quality issue. Flagging preserves traceability.
- Why match the prior calendar month? Electricity generation is seasonal. A month-on-month comparison answers a different question.
- What is unverified? Native Power BI Desktop execution. Schema-valid JSON does not prove DAX calculations or visual rendering work.
- What did AI assist with? Code, documentation and report scaffolding. Explain the actual checks and changes you have personally reviewed; do not claim independent implementation of unfamiliar parts.

## Make your next contribution

Create a branch called `add-period-comparison`, add a short SQL query comparing the selected 12-month period to its prior period, and document the result. Run the tests, review the diff, commit a focused change and open a pull request. This is more valuable practice than adding decorative badges or artificial commits.

Before listing this project as completed Power BI work, open it in Desktop, refresh, inspect all visuals and save a verified screenshot. Until then describe it as Python/SQL energy analysis with an interactive dashboard and a Power BI model in development.
