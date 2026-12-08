# Open the Power BI project

1. Download or clone the entire repository, retaining the folder structure.
2. In Power BI Desktop, open `powerbi/Electricity.pbip`. If your Desktop version requests enabling Power BI project files, follow its project-file setting prompt.
3. Open Transform data → Edit parameters. Set `SourceFolder` to the absolute path of `data/processed`, for example `C:/Users/Jasmine/Projects/canadian-electricity-dashboard/data/processed`.
4. Apply changes and refresh.
5. Select **one geography** and choose **2025-10 through 2026-09** for the example reporting period. The report initially has the full snapshot period; a full-period year-over-year measure will be blank because 2015 is outside the extract.
6. Check Alberta generation is approximately **85.27 TWh** and wind/solar share **23.57%** for that 12-month period.
7. Inspect the relationships, Power Query steps and measures, then save locally. Publish only after reviewing the rendered report yourself.

## Model

Monthly contains one row per geography/month. FuelGeneration contains non-overlapping generation components. Date and Province filter both fact tables. The report has KPI cards, date/geography slicers, a monthly trend, a fuel chart and a comparison table.

Measures use one geography at a time, defaulting to Alberta if none or multiple are selected. This prevents adding Canada's total to provincial data. The comparison table evaluates each row's geography individually. A production extension could replace the fallback with an explicit selection-required message.

`Generation YoY %` compares matching calendar months only when current/prior coverage counts match. Wind/solar share uses the sum of generation in the selected period divided by the published total. Percentage-point change and percentage growth are different measures.

## Limitations

PBIR files were checked against Microsoft's published JSON schemas and model relationships were checked structurally. Native Desktop load, refresh, visual rendering, DAX and M evaluation remain unverified. If Desktop reports an issue, retain the error text and validate the model before using screenshots or claiming a finished Power BI dashboard. The independent HTML dashboard provides an immediately usable view of the same exported data.

The source snapshot is frozen, not a live feed. Run the Python pipeline to regenerate the reporting tables. Schema validation is optional: `pip install jsonschema`, then `python tools/validate_powerbi.py` (network required for Microsoft's schemas on the first run).

## Final Desktop acceptance checks

After refreshing, select Alberta and October 2025–September 2026. The source-derived reference values are:

| Metric | Expected unrounded value | Typical displayed value |
| --- | ---: | ---: |
| Generation | 85.274318 TWh | 85.3 TWh |
| Wind + solar share | 23.5709712741% | 23.6% |
| Generation YoY | −0.4015272565% | −0.4% |
| Share change | +2.9866352381 percentage points | +3.0 pp |

Check each slicer and visual, then select Saskatchewan and confirm 26.262779 TWh and 9.9997490745% wind/solar share for the same period. An early period without full prior-year coverage should have blank prior-year KPIs. Check that the report uses the single-geography fallback described above when nothing or multiple geographies are selected.

Only after those checks pass should the verification record be updated to say Desktop-verified. Do not describe the web screenshot as a Power BI screenshot.
