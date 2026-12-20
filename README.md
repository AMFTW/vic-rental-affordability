# Victorian Rental Affordability, 2021–2026

How far have rents in Victoria moved since the 2021 Census, and where are they hardest to afford? This project joins 27 years of Victorian Government rent data with 2021 Census household incomes, using a SQL pipeline in DuckDB with data-quality checks, and feeds a Power BI dashboard.

**Data:** 155,019 quarterly rent medians across 79 councils and 146 suburb groups (1999–2026), plus 2021 Census household income for every Victorian council.
**Stack:** Python (ingest) · DuckDB SQL (models and checks) · Power BI (dashboard) · matplotlib (README charts)

## Power BI dashboard

Three pages, built in Power BI Desktop from the star-schema exports: [`dashboard/vic_rental_affordability.pbix`](dashboard/vic_rental_affordability.pbix) · [PDF version](dashboard/vic_rental_affordability.pdf)

**Overview:** headline numbers and Victoria's rent trend by property type, 1999–2026.

![Overview page](dashboard/overview.png)

**Affordability by council:** 2026 rent as a share of 2021 income for every council, with the 30% rental-stress line, plus a sortable table.

![Affordability by council page](dashboard/affordability_by_council.png)

**Suburb growth:** the 15 fastest-growing suburb groups, filterable by property type.

![Suburb growth page](dashboard/suburb_growth.png)

## Key findings

1. **Victoria's median weekly rent for new leases rose 44% in five years**, from $390 (June 2021) to $560 (June 2026). One-bedroom flats rose fastest, up 61% from $310 to $500, partly because they started from a COVID-era low: the 1-bedroom median fell from $380 (March 2020) to $310 (June 2021).

![Victorian rent trend](charts/victoria_rent_trend.png)

2. **Inner Melbourne grew fastest, but much of that was recovery.** CBD–St Kilda Rd (+84%), Docklands (+82%) and Southbank (+75%) top the 2021–26 list, but they also fell furthest during COVID. The CBD median dropped from $540 (December 2019) to $370 (June 2021) before reaching $680, so it's up 26% on pre-COVID levels rather than 84%. Choosing the start date changes the story, which is why the dashboard lets you pick it. Across all suburb groups, Melbourne's grew a median 46% against 39% for regional ones.

![Fastest suburb growth](charts/suburb_growth_top12.png)

3. **Affordability is worst in lower-income regional councils, not the expensive inner city.** At the 2021 Census, 6 of 76 councils had a median rent above 30% of median household income (the usual rental stress line). Five were regional (Bass Coast, Central Goldfields, Mount Alexander, East Gippsland, Mansfield), plus Mornington Peninsula.

4. **2026 rents have moved well past 2021 incomes.** Measured against 2021 incomes, today's median rent would be over 30% of income in 55 of 76 councils. The share of households that could rent the median home for under 30% of their income falls from 57% to 43% in the typical regional council, and from 65% to 49% in the typical metro council. *Incomes have also grown since 2021, so this overstates current stress. It shows the direction and the gap, not a 2026 affordability figure.*

![Affordability by council](charts/affordability_by_council.png)

5. **Geelong:** the median rent rose from $415 to $530 (+28%), slower than Melbourne. But Geelong's 2021 median household income ($1,592 a week) is below the state's ($1,759), so the June 2026 rent equals 33% of it. Corio had the fastest growth of any Geelong suburb group (+39%, $305 to $425).

## How it works

```
DFFH rent workbooks (xlsx, wide)      ABS Census 2021 G33 (income brackets)
            │                                      │
        ingest.py                            fetch_abs.py
  (unpivot 7 sheets × 100+ quarters)                │
            ▼                                      ▼
   data/staging/*.csv  ───────────►  DuckDB (build.py runs sql/ in order)
                                      01_staging      load + type
                                      02_income       bracket counts → median income (interpolated)
                                      03_crosswalk    match council names across sources
                                      04_affordability rent ÷ income, % of households who can afford it
                                      05_trends       suburb growth, Victoria trend
                                           │
                       data-quality checks │ (build fails if any check fails)
                                           ▼
                           exports/*.csv  →  Power BI dashboard
```

### Details worth knowing

- **Median income from brackets.** The Census table gives household counts per income bracket, not a median. `02_income.sql` builds the cumulative distribution and interpolates inside the bracket that holds the 50th percentile. Checked against ABS published figures, it matches exactly: **$1,759/week for Victoria** and **$1,592/week for Greater Geelong**. The build fails if the Victorian figure drifts more than 3% from the published one.
- **Who can afford the median rent.** The same bracket distribution gives the share of households earning at least rent ÷ 0.30, using a reusable DuckDB SQL macro.
- **Name matching.** Six councils are named differently in the two sources: Merri-bek was "Moreland" at the 2021 Census, the rent workbook truncates "Mornington Penin'a", and ABS adds "(Vic.)" to some names. A normalised join plus an override table matches all 79, and the build fails if any council is left unmatched.
- **A quirk in the government file.** "Victoria" appears in two summary blocks of the rent workbook. The two copies disagree by 1–2 bonds in 14 quarters (medians match). A duplicate check caught this, and the pipeline keeps the "Table Total" row.
- **Small areas are excluded.** Suburb growth needs at least 30 new bonds in both years, so a handful of leases can't produce a misleading percentage. Loddon, Queenscliffe and West Wimmera are left out of the affordability table because they don't have a reportable median rent for both periods.

## Limitations

- **Rents are for new leases** (bonds lodged), not all tenancies. Sitting tenants usually pay less, so these medians overstate what existing renters pay.
- **Medians of medians.** All-properties medians compare different property mixes over time and across areas.
- **Incomes are 2021 Census values.** A natural next step is to index incomes forward with the ABS Wage Price Index for Victoria.
- **Renters' incomes aren't the same as all households' incomes.** Renting households typically earn less than average, so true rental stress among renters is higher than these all-household ratios suggest.

## Run it

```bash
pip install -r requirements.txt
python ingest.py     # xlsx -> data/staging/*.csv
python build.py      # SQL models + checks -> warehouse.duckdb, exports/*.csv
python charts.py     # charts/*.png
```

`data/raw/` holds the source files, so the pipeline runs offline. `fetch_abs.py` refreshes the Census table from the ABS API.

The finished dashboard is in `dashboard/`. To rebuild it from scratch, see **[POWERBI.md](POWERBI.md)**.

## Sources and licences

- Victorian Department of Families, Fairness and Housing, *Rental Report*: Moving annual median rent by suburb and town; Quarterly median rents by local government area (June quarter 2026 releases). [DataVic](https://discover.data.vic.gov.au/dataset/rental-report-quarterly-moving-annual-rents-by-suburb-and-town), CC BY 4.0.
- Australian Bureau of Statistics, 2021 Census General Community Profile, table G33 (household income by LGA), CC BY 4.0.

Author: Aryaman Melwani
