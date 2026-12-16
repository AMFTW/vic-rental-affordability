-- Staging: load the tidy CSVs and the raw ABS Census table.

CREATE OR REPLACE TABLE stg_rents AS
SELECT
    geography,
    region,
    area,
    is_summary,
    dwelling_type,
    CAST(quarter_end AS DATE)          AS quarter_end,
    CAST(bond_count AS INTEGER)        AS bond_count,
    CAST(median_weekly_rent AS DOUBLE) AS median_weekly_rent
FROM read_csv_auto('data/staging/rents_lga.csv')
UNION ALL
SELECT
    geography, region, area, is_summary, dwelling_type,
    CAST(quarter_end AS DATE), CAST(bond_count AS INTEGER), CAST(median_weekly_rent AS DOUBLE)
FROM read_csv_auto('data/staging/rents_suburb.csv');

CREATE OR REPLACE TABLE stg_census_g33 AS
SELECT *
FROM read_csv_auto('data/raw/abs_census2021_g33_lga_vic.csv')
WHERE tot_tot > 0;  -- drops the "No usual address" and "Migratory" pseudo-areas
