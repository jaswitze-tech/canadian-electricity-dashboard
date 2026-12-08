# Data dictionary and quality review

## Source grain

One observation per month, geography and generation category, restricted to total producer classes. Source fields retain REF_DATE, GEO, producer class, generation type, units, scalar factor, value, status and vector identifier. The compressed extract contains 4,386 observations across 129 months and five geographies.

## Reporting fields

| Field | Meaning |
| --- | --- |
| month | First day of source reference month, ISO date |
| province | Geography label; also includes the separate Canada benchmark |
| total_mwh | Published all-generation total |
| wind_mwh / solar_mwh | Published generation by these technologies |
| hydro_mwh / combustible_mwh | Published generation components |
| wind_solar_share_pct | 100 × (wind + solar) / official total |
| prior_year_mwh | Total for exactly the same calendar month one year earlier |
| generation_yoy_pct | 100 × (current − prior) / prior; null if unavailable |
| residual_mwh | Published total minus sum of non-overlapping components |

See CSV headers for additional year/month and reconciliation metadata. A null differs from an explicit source zero. No unavailable categories are imputed.

## Checks

The pipeline rejects duplicate observation keys, negative values and unexpected units/scales. It checks expected component coverage, reports missing values, validates share bounds in tests and reconciles components to totals with a 10 MWh absolute reporting threshold. That threshold is a project rule, not a Statistics Canada quality standard.

Flagged records in this snapshot:

| Month | Geography | Residual MWh |
| --- | --- | ---: |
| 2026-08 | British Columbia | 2,389 |
| 2026-08 | Canada | 2,389 |
| 2022-03 | Ontario | −300 |
| 2022-03 | Canada | −300 |

No source values were overwritten. The extract has no suppressed/missing values in its selected scope; handling of missing statuses is nevertheless tested. Coverage starts in 2016 to avoid mixing the earlier reporting scope with this extract. Generation data alone cannot establish demand, reliability, fuel consumption, prices or emissions.
