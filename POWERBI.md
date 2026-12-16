# Building the Power BI dashboard

About 45 minutes in Power BI Desktop (free from the Microsoft Store). Everything loads from the CSVs in `exports/`, which `build.py` produces.

The finished report has three pages:
1. **Overview:** Victoria's rent trend and headline numbers.
2. **Affordability by council:** rent as a share of income, and who can afford the median rent.
3. **Suburb explorer:** rents and growth for any suburb group and property type.

When it's done, save it as `dashboard/vic_rental_affordability.pbix`. Then export each page as an image (File → Export → Export to PDF, or take screenshots) into `dashboard/`, so people without Power BI can see it on GitHub.

## 1. Load the data

Home → Get data → Text/CSV, and load each file from `exports/`:

| File | What it is | Rows |
|---|---|---|
| `fact_rent_quarterly.csv` | Median weekly rent and new-bond count per area, property type and quarter (1999–2026) | 155,019 |
| `dim_lga.csv` | The 79 councils, their region and metro/regional flag, and their ABS code | 79 |
| `lga_affordability.csv` | One row per council: 2021 income, 2021 and 2026 rents, rent-to-income, % of households that can afford the median rent | 76 |
| `suburb_growth.csv` | Suburb-group rent growth, June 2021 to June 2026, by property type | 855 |
| `vic_rent_trend.csv` | Victoria, Metro and Non-Metro quarterly medians | 2,289 |
| `income_brackets.csv` | Households in each weekly income bracket per council (2021 Census) | 1,360 |

In Power Query, check these column types: `quarter_end` → Date; rents, incomes and percentages → Decimal number; `bond_count` → Whole number; `lga_code` → Text. Click **Close & Apply**.

## 2. Model the relationships

Model view → Manage relationships → New:

- `dim_lga[lga_name]` 1 → * `lga_affordability[lga_name]`
- `dim_lga[lga_code]` 1 → * `income_brackets[lga_code]`
- `dim_lga[lga_name]` 1 → * `fact_rent_quarterly[area]`. This only matches rows where `geography = "lga"`, which is intended; suburb rows stay unrelated.

Then add a date table (Modeling → New table):

```DAX
Date = CALENDAR(DATE(1999, 1, 1), DATE(2026, 12, 31))
```

Mark it as a date table, and relate `Date[Date]` 1 → * `fact_rent_quarterly[quarter_end]`.

## 3. Measures

Create a blank table called `_Measures` (Enter data → OK), then add:

```DAX
Median Rent = AVERAGE ( fact_rent_quarterly[median_weekly_rent] )
-- Each row is already a median, so averaging one area/type/quarter returns it unchanged.
-- Only use this measure with area, property type and quarter all in context.

New Bonds = SUM ( fact_rent_quarterly[bond_count] )

Rent Jun 2026 =
CALCULATE ( [Median Rent], fact_rent_quarterly[quarter_end] = DATE ( 2026, 6, 30 ) )

Rent Jun 2021 =
CALCULATE ( [Median Rent], fact_rent_quarterly[quarter_end] = DATE ( 2021, 6, 30 ) )

Rent Growth % = DIVIDE ( [Rent Jun 2026] - [Rent Jun 2021], [Rent Jun 2021] )

Councils Above 30% (2021) =
COUNTROWS ( FILTER ( lga_affordability, lga_affordability[rent_share_of_income_2021] > 30 ) )

Councils Above 30% (2026 rents) =
COUNTROWS ( FILTER ( lga_affordability, lga_affordability[rent_2026_share_of_2021_income] > 30 ) )

Median Rent Share 2021 = MEDIAN ( lga_affordability[rent_share_of_income_2021] )
```

Format the growth measure as a percentage and the rents as currency with 0 decimals.

## 4. Pages

**Page 1: Overview**
- **Card row:** Victoria median rent June 2026 ($560), growth since June 2021 (+43.6%), councils over 30% of income with 2026 rents (55 of 76).
- **Line chart:** from `vic_rent_trend`, with `quarter_end` on the x-axis and `median_weekly_rent` on the y-axis. Filter `series = Victoria` and use `dwelling_type` as the legend (1 bedroom flat, 2 bedroom flat, 3 bedroom house).
- **Slicer:** `dwelling_type`.

**Page 2: Affordability by council**
- **Scatter chart:** `lga_affordability`, with `income_2021` on X, `rent_2026_share_of_2021_income` on Y, `metro_regional` as the legend and `lga_name` as details. Add a constant Y line at 30 (Analytics pane → Constant line) labelled "rental stress threshold".
- **Table:** council, income, rent Sep 2021, rent Jun 2026, growth, % of households that can afford it in 2021 and in 2026. Sort by the 2026 share, and add conditional formatting (a background colour scale on the share column).
- **Slicers:** `metro_regional` and `region`.
- **Text box:** "Incomes are from the 2021 Census. The 2026 column shows how far rents have moved ahead of 2021 incomes, not current affordability."

**Page 3: Suburb explorer**
- **Slicers:** `fact_rent_quarterly[geography]` (pre-set to "suburb"), `area` (search on) and `dwelling_type`.
- **Line chart:** `quarter_end` on the x-axis and `[Median Rent]` on the y-axis.
- **Bar chart:** from `suburb_growth`, with `suburb_group` on the axis and `growth_pct` as the value. Filter Top N 15 by growth and use `dwelling_type` as a slicer.

## 5. Publish (optional)

With a free Power BI account using your Deakin email, you can use Publish → My workspace. To share publicly: open the report in the Power BI service → File → Embed report → **Publish to web**, if your organisation allows it. Otherwise, the page images in `dashboard/` are the shareable version.
