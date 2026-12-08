-- National values are never added to provincial values. Total is not a fuel.
DROP VIEW IF EXISTS monthly_metrics;
CREATE VIEW monthly_metrics AS
WITH pivoted AS (
 SELECT month, province,
 MAX(CASE WHEN fuel='Total' THEN generation_mwh END) AS total_mwh,
 MAX(CASE WHEN fuel='Wind' THEN generation_mwh END) AS wind_mwh,
 MAX(CASE WHEN fuel='Solar' THEN generation_mwh END) AS solar_mwh,
 MAX(CASE WHEN fuel='Hydro' THEN generation_mwh END) AS hydro_mwh,
 MAX(CASE WHEN fuel='Combustible' THEN generation_mwh END) AS combustible_mwh
 FROM generation GROUP BY month,province
)
SELECT a.*, CAST(substr(a.month,1,4) AS INTEGER) AS year,
 CAST(substr(a.month,6,2) AS INTEGER) AS month_number,
 100.0*(a.wind_mwh+a.solar_mwh)/NULLIF(a.total_mwh,0) AS wind_solar_share_pct,
 100.0*a.combustible_mwh/NULLIF(a.total_mwh,0) AS combustible_share_pct,
 p.total_mwh AS prior_year_mwh,
 100.0*(a.total_mwh-p.total_mwh)/NULLIF(p.total_mwh,0) AS generation_yoy_pct
FROM pivoted a LEFT JOIN pivoted p
 ON p.province=a.province AND p.month=date(a.month,'-1 year');

DROP VIEW IF EXISTS reconciliation;
CREATE VIEW reconciliation AS
SELECT month,province,
 MAX(CASE WHEN fuel='Total' THEN generation_mwh END) AS total_mwh,
 SUM(CASE WHEN fuel!='Total' THEN generation_mwh END) AS components_mwh,
 MAX(CASE WHEN fuel='Total' THEN generation_mwh END)
   - SUM(CASE WHEN fuel!='Total' THEN generation_mwh END) AS residual_mwh,
 SUM(CASE WHEN fuel!='Total' AND generation_mwh IS NOT NULL THEN 1 ELSE 0 END) AS reported_components,
 CASE province WHEN 'Canada' THEN 7 WHEN 'British Columbia' THEN 6
   WHEN 'Ontario' THEN 6 ELSE 5 END AS expected_components
FROM generation GROUP BY month,province;
