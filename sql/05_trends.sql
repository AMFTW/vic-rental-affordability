-- Rent trends.

-- Victoria-wide quarterly median by dwelling type (for the headline trend chart).
CREATE OR REPLACE TABLE vic_rent_trend AS
-- "Victoria" appears twice in the workbook: in the "Table Total" block and in
-- the Metro/Non-Metro block. The two copies disagree by 1-2 bonds in 14
-- quarters (medians match), so we keep the Table Total row.
SELECT area AS series, dwelling_type, quarter_end, median_weekly_rent, bond_count
FROM stg_rents
WHERE geography = 'lga' AND is_summary
  AND NOT (area = 'Victoria' AND region = 'METRO NON-METRO')
ORDER BY series, dwelling_type, quarter_end;

-- Suburb-group growth, June 2021 -> June 2026, by dwelling type.
-- Only areas with at least 30 new bonds in both years, so a handful of leases
-- can't produce a misleading percentage.
CREATE OR REPLACE TABLE suburb_growth AS
WITH by_year AS (
    SELECT
        region,
        area AS suburb_group,
        dwelling_type,
        MAX(CASE WHEN quarter_end = DATE '2021-06-30' THEN median_weekly_rent END) AS rent_jun_2021,
        MAX(CASE WHEN quarter_end = DATE '2026-06-30' THEN median_weekly_rent END) AS rent_jun_2026,
        MAX(CASE WHEN quarter_end = DATE '2021-06-30' THEN bond_count END)         AS bonds_2021,
        MAX(CASE WHEN quarter_end = DATE '2026-06-30' THEN bond_count END)         AS bonds_2026
    FROM stg_rents
    WHERE geography = 'suburb'
    GROUP BY 1, 2, 3
)
SELECT
    *,
    ROUND(100.0 * (rent_jun_2026 / rent_jun_2021 - 1), 1) AS growth_pct,
    CASE WHEN region IN ('Ballarat', 'Bendigo', 'Geelong', 'Other Regional Centres')
         THEN 'Regional' ELSE 'Melbourne' END AS metro_regional,
    RANK() OVER (PARTITION BY dwelling_type ORDER BY rent_jun_2026 / rent_jun_2021 DESC) AS growth_rank
FROM by_year
WHERE rent_jun_2021 IS NOT NULL AND rent_jun_2026 IS NOT NULL
  AND bonds_2021 >= 30 AND bonds_2026 >= 30;
