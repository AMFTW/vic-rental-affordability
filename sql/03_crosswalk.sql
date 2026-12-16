-- The rent data and the Census name LGAs differently. Normalise both sides,
-- then patch the cases normalisation can't fix. The build fails if any rental
-- LGA is left without a Census match (see build.py).

CREATE OR REPLACE TABLE lga_name_overrides (rent_name VARCHAR, abs_name VARCHAR);
INSERT INTO lga_name_overrides VALUES
    ('Merri-bek', 'Moreland'),                       -- renamed in 2022, after the Census
    ('Mornington Penin''a', 'Mornington Peninsula');  -- truncated in the rent workbook

CREATE OR REPLACE TABLE dim_lga AS
WITH rent_lgas AS (
    SELECT DISTINCT region, area AS lga_name
    FROM stg_rents
    WHERE geography = 'lga' AND NOT is_summary
),
normalised_abs AS (
    SELECT
        lga_code,
        lga_name_abs,
        lower(replace(replace(lga_name_abs, ' (Vic.)', ''), '-', ' ')) AS join_key
    FROM dim_lga_income
)
SELECT
    r.lga_name,
    r.region,
    CASE WHEN r.region LIKE '%Metro%' THEN 'Metro' ELSE 'Regional' END AS metro_regional,
    a.lga_code,
    a.lga_name_abs
FROM rent_lgas r
LEFT JOIN lga_name_overrides o ON o.rent_name = r.lga_name
LEFT JOIN normalised_abs a
       ON a.join_key = lower(replace(coalesce(o.abs_name, r.lga_name), '-', ' '));
