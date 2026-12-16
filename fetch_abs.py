"""
Re-downloads the ABS 2021 Census table G33 (household income by weekly income
bracket) for every Victorian local government area, from the ABS's public
ArcGIS REST service. The result is already committed as
data/raw/abs_census2021_g33_lga_vic.csv; run this only to refresh it.

Source: Australian Bureau of Statistics, 2021 Census General Community Profile,
table G33 (CC BY 4.0).
"""
import csv
import json
import urllib.parse
import urllib.request

SERVICE = "https://geo.abs.gov.au/arcgis/rest/services/Hosted/ABS_2021_Census_G33_LGA/FeatureServer/0/query"
BRACKETS = [
    "negative_nil_income_tot", "hi_1_149_tot", "hi_150_299_tot", "hi_300_399_tot",
    "hi_400_499_tot", "hi_500_649_tot", "hi_650_799_tot", "hi_800_999_tot",
    "hi_1000_1249_tot", "hi_1250_1499_tot", "hi_1500_1749_tot", "hi_1750_1999_tot",
    "hi_2000_2499_tot", "hi_2500_2999_tot", "hi_3000_3499_tot", "hi_3500_3999_tot",
    "hi_4000_more_tot",
]
FIELDS = ["lga_code_2021", "lga_name_2021", *BRACKETS,
          "partial_income_stated_tot", "all_incomes_not_stated_tot", "tot_tot"]


def main():
    params = {
        "where": "lga_code_2021 LIKE '2%'",  # Victorian LGA codes start with 2
        "outFields": ",".join(FIELDS),
        "returnGeometry": "false",
        "orderByFields": "lga_code_2021",
        "f": "json",
    }
    with urllib.request.urlopen(f"{SERVICE}?{urllib.parse.urlencode(params)}") as resp:
        features = json.load(resp)["features"]
    with open("data/raw/abs_census2021_g33_lga_vic.csv", "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        for feature in features:
            writer.writerow({k: feature["attributes"][k] for k in FIELDS})
    print(f"Wrote {len(features)} Victorian LGAs")


if __name__ == "__main__":
    main()
