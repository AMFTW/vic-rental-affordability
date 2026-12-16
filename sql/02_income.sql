-- Household income by LGA from the 2021 Census (table G33).
--
-- G33 gives counts of households in weekly income brackets, not a median, so
-- we (1) unpivot the brackets into rows, (2) build a cumulative distribution,
-- and (3) linearly interpolate inside the bracket that contains the 50th
-- percentile. Households with partial or no income stated are excluded, as
-- ABS does when it calculates medians.

CREATE OR REPLACE TABLE income_brackets AS
WITH unpivoted AS (
    UNPIVOT stg_census_g33
    ON negative_nil_income_tot, hi_1_149_tot, hi_150_299_tot, hi_300_399_tot,
       hi_400_499_tot, hi_500_649_tot, hi_650_799_tot, hi_800_999_tot,
       hi_1000_1249_tot, hi_1250_1499_tot, hi_1500_1749_tot, hi_1750_1999_tot,
       hi_2000_2499_tot, hi_2500_2999_tot, hi_3000_3499_tot, hi_3500_3999_tot,
       hi_4000_more_tot
    INTO NAME bracket VALUE households
),
bounds AS (
    SELECT
        CAST(lga_code_2021 AS VARCHAR) AS lga_code,
        lga_name_2021                 AS lga_name_abs,
        bracket,
        households,
        -- weekly income bounds parsed from the column name, e.g. hi_1250_1499_tot
        CASE bracket
            WHEN 'negative_nil_income_tot' THEN 0
            ELSE CAST(split_part(bracket, '_', 2) AS DOUBLE)
        END AS lower_bound,
        CASE bracket
            WHEN 'negative_nil_income_tot' THEN 1
            WHEN 'hi_4000_more_tot'        THEN 5000   -- open-ended top bracket (never holds a median here)
            ELSE CAST(split_part(bracket, '_', 3) AS DOUBLE) + 1
        END AS upper_bound
    FROM unpivoted
)
SELECT
    *,
    SUM(households) OVER w                                AS cum_households,
    SUM(households) OVER w - households                   AS cum_before,
    SUM(households) OVER (PARTITION BY lga_code)          AS stated_households
FROM bounds
WINDOW w AS (PARTITION BY lga_code ORDER BY lower_bound ROWS UNBOUNDED PRECEDING);

-- Median weekly household income per LGA (linear interpolation).
CREATE OR REPLACE TABLE dim_lga_income AS
SELECT
    lga_code,
    lga_name_abs,
    stated_households,
    ROUND(lower_bound + (stated_households / 2.0 - cum_before) / households
          * (upper_bound - lower_bound), 0) AS median_weekly_household_income_2021
FROM income_brackets
WHERE cum_before < stated_households / 2.0
  AND cum_households >= stated_households / 2.0;

-- Same calculation for Victoria as a whole, used to sanity-check the method
-- against the ABS published figure ($1,759).
CREATE OR REPLACE TABLE check_victoria_median AS
WITH vic AS (
    SELECT lower_bound, upper_bound, SUM(households) AS households
    FROM income_brackets GROUP BY 1, 2
), cum AS (
    SELECT *, SUM(households) OVER (ORDER BY lower_bound) AS cum_households,
           SUM(households) OVER (ORDER BY lower_bound) - households AS cum_before,
           SUM(households) OVER () AS total
    FROM vic
)
SELECT ROUND(lower_bound + (total / 2.0 - cum_before) / households * (upper_bound - lower_bound), 0)
       AS victoria_median_weekly_household_income_2021
FROM cum
WHERE cum_before < total / 2.0 AND cum_households >= total / 2.0;

-- Share of an LGA's households whose income is at least X per week,
-- interpolating within brackets. Used for "who can afford the median rent".
CREATE OR REPLACE MACRO share_with_income_at_least(p_lga, p_threshold) AS (
    SELECT 1 - SUM(
        CASE
            WHEN p_threshold >= upper_bound THEN households
            WHEN p_threshold <= lower_bound THEN 0
            ELSE households * (p_threshold - lower_bound) / (upper_bound - lower_bound)
        END) / MAX(stated_households)
    FROM income_brackets
    WHERE lga_code = p_lga
);
