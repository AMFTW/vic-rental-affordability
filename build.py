"""
Step 2: run the SQL models in DuckDB, check the results, and export the tables
Power BI loads.

    python ingest.py   # xlsx -> tidy CSV
    python build.py    # SQL models -> warehouse.duckdb + exports/*.csv

Data-quality checks stop the build if something is wrong (for example a rental
LGA that doesn't match a Census LGA, or the income method drifting away from
the ABS published Victorian median).
"""
from pathlib import Path

import duckdb

SQL_DIR = Path("sql")
EXPORTS = Path("exports")
ABS_PUBLISHED_VIC_MEDIAN = 1759  # 2021 Census, median weekly household income, Victoria


def check(con, condition_sql, message):
    bad = con.execute(condition_sql).fetchall()
    if bad:
        raise SystemExit(f"Data check failed: {message}: {bad[:5]}")


def main():
    Path("warehouse.duckdb").unlink(missing_ok=True)
    con = duckdb.connect("warehouse.duckdb")
    for sql_file in sorted(SQL_DIR.glob("*.sql")):
        con.execute(sql_file.read_text())
        print(f"ran {sql_file.name}")

    # --- data-quality checks -------------------------------------------------
    check(con, "SELECT lga_name FROM dim_lga WHERE lga_code IS NULL",
          "rental LGAs without a Census match")
    check(con, "SELECT lga_code, COUNT(*) FROM dim_lga_income GROUP BY 1 HAVING COUNT(*) <> 1",
          "LGAs with no or multiple median brackets")
    check(con, "SELECT * FROM stg_rents WHERE median_weekly_rent <= 0 OR median_weekly_rent > 5000",
          "implausible rents")
    check(con, "SELECT series, dwelling_type, quarter_end FROM vic_rent_trend GROUP BY ALL HAVING COUNT(*) > 1",
          "duplicate rows in the Victoria trend")
    vic = con.execute("SELECT * FROM check_victoria_median").fetchone()[0]
    if abs(vic - ABS_PUBLISHED_VIC_MEDIAN) / ABS_PUBLISHED_VIC_MEDIAN > 0.03:
        raise SystemExit(f"Income method off: computed {vic}, ABS publishes {ABS_PUBLISHED_VIC_MEDIAN}")
    print(f"checks passed (Victoria median from brackets: ${vic:,.0f}/wk vs ABS ${ABS_PUBLISHED_VIC_MEDIAN:,}/wk)")

    # --- exports for Power BI (a small star schema) ----------------------------
    EXPORTS.mkdir(exist_ok=True)
    exports = {
        "fact_rent_quarterly": "SELECT geography, area, region, dwelling_type, quarter_end, bond_count, "
                               "median_weekly_rent FROM stg_rents WHERE NOT is_summary",
        "dim_lga": "SELECT * FROM dim_lga",
        "lga_affordability": "SELECT * FROM lga_affordability ORDER BY rent_share_of_income_2021 DESC",
        "suburb_growth": "SELECT * FROM suburb_growth ORDER BY dwelling_type, growth_rank",
        "vic_rent_trend": "SELECT * FROM vic_rent_trend",
        "income_brackets": "SELECT lga_code, lga_name_abs, lower_bound, upper_bound, households "
                           "FROM income_brackets ORDER BY lga_code, lower_bound",
    }
    for name, query in exports.items():
        con.execute(f"COPY ({query}) TO '{EXPORTS / name}.csv' (HEADER)")
        n = con.execute(f"SELECT COUNT(*) FROM ({query})").fetchone()[0]
        print(f"exported {name}.csv ({n:,} rows)")
    con.close()


if __name__ == "__main__":
    main()
