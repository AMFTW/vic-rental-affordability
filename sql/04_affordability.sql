-- Rental affordability by LGA.
--
-- Rent: DFFH quarterly median weekly rent, all property types.
-- Income: 2021 Census median weekly household income (computed in 02_income.sql).
-- Benchmark: rent above 30% of household income is the standard "rental stress"
-- threshold used by Australian housing researchers.
--
-- 2021 figures pair the September 2021 rent quarter with the August 2021
-- Census, so rent and income come from the same time. 2026 figures compare
-- June 2026 rents with 2021 incomes, so they show how far rents have moved
-- ahead of 2021 incomes; they are not a measure of 2026 affordability.

CREATE OR REPLACE TABLE lga_affordability AS
WITH rent AS (
    SELECT
        area AS lga_name,
        MAX(CASE WHEN quarter_end = DATE '2021-09-30' THEN median_weekly_rent END) AS rent_sep_2021,
        MAX(CASE WHEN quarter_end = DATE '2026-06-30' THEN median_weekly_rent END) AS rent_jun_2026,
        MAX(CASE WHEN quarter_end = DATE '2026-06-30' THEN bond_count END)         AS new_bonds_jun_2026
    FROM stg_rents
    WHERE geography = 'lga' AND NOT is_summary AND dwelling_type = 'All properties'
    GROUP BY 1
)
SELECT
    l.lga_name,
    l.region,
    l.metro_regional,
    l.lga_code,
    i.median_weekly_household_income_2021                                   AS income_2021,
    r.rent_sep_2021,
    r.rent_jun_2026,
    r.new_bonds_jun_2026,
    ROUND(100.0 * (r.rent_jun_2026 / r.rent_sep_2021 - 1), 1)              AS rent_growth_pct_2021_2026,
    ROUND(100.0 * r.rent_sep_2021 / i.median_weekly_household_income_2021, 1) AS rent_share_of_income_2021,
    ROUND(100.0 * r.rent_jun_2026 / i.median_weekly_household_income_2021, 1) AS rent_2026_share_of_2021_income,
    -- share of local households that could pay the median rent with <= 30% of income
    ROUND(100.0 * share_with_income_at_least(l.lga_code, r.rent_sep_2021 / 0.30), 1) AS pct_households_can_afford_2021,
    ROUND(100.0 * share_with_income_at_least(l.lga_code, r.rent_jun_2026 / 0.30), 1) AS pct_households_can_afford_2026_at_2021_income
FROM dim_lga l
JOIN dim_lga_income i USING (lga_code)
JOIN rent r USING (lga_name)
WHERE r.rent_sep_2021 IS NOT NULL AND r.rent_jun_2026 IS NOT NULL;
