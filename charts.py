"""Step 3: charts for the README, drawn from the warehouse tables."""
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

OUT = Path("charts")
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"  # validated categorical slots 1-3

plt.rcParams.update({
    "font.size": 11, "axes.edgecolor": GRID, "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.titleweight": "bold",
    "axes.titlesize": 13, "axes.titlecolor": TEXT, "axes.spines.top": False,
    "axes.spines.right": False, "figure.dpi": 150,
})


def style(ax):
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def trend(con):
    df = con.execute("""
        SELECT dwelling_type, quarter_end, median_weekly_rent FROM vic_rent_trend
        WHERE series = 'Victoria' AND dwelling_type IN ('1 bedroom flat', '2 bedroom flat', '3 bedroom house')
        ORDER BY quarter_end""").df()
    fig, ax = plt.subplots(figsize=(9, 4.8))
    for (name, color) in [("2 bedroom flat", BLUE), ("3 bedroom house", ORANGE), ("1 bedroom flat", AQUA)]:
        s = df[df.dwelling_type == name]
        ax.plot(s.quarter_end, s.median_weekly_rent, color=color, linewidth=2, label=name)
        last = s.iloc[-1]
        ax.annotate(f"{name}  \\${last.median_weekly_rent:.0f}", (last.quarter_end, last.median_weekly_rent),
                    xytext=(6, 0), textcoords="offset points", va="center", color=TEXT, fontsize=10)
    ax.axvspan(mdates.datestr2num("2021-06-30"), mdates.datestr2num("2026-06-30"), color="#f2f2f2", zorder=0)
    ax.text(mdates.datestr2num("2021-09-30"), 95, "Jun 2021 to Jun 2026", color=MUTED, fontsize=9)
    ax.set_title("Victorian median weekly rent for new leases, 1999-2026", loc="left")
    ax.set_ylabel("Median weekly rent ($)")
    ax.set_ylim(0, None)
    ax.set_xlim(right=mdates.datestr2num("2031-06-30"))
    style(ax)
    fig.text(0.01, 0.01, "Source: DFFH Rental Report, quarterly median rents (CC BY 4.0)", color=MUTED, fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT / "victoria_rent_trend.png")


def growth(con):
    df = con.execute("""
        SELECT suburb_group, rent_jun_2021, rent_jun_2026, growth_pct FROM suburb_growth
        WHERE dwelling_type = 'All properties' ORDER BY growth_pct DESC LIMIT 12""").df().iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 5.2))
    ax.barh(df.suburb_group, df.growth_pct, color=BLUE, height=0.62)
    for y, (pct, a, b) in enumerate(zip(df.growth_pct, df.rent_jun_2021, df.rent_jun_2026)):
        ax.text(pct + 1, y, f"+{pct:.0f}%  (\\${a:.0f} to \\${b:.0f})", va="center", fontsize=9, color=TEXT)
    ax.set_title("Fastest rent growth by suburb group, June 2021 to June 2026", loc="left")
    ax.set_xlabel("Change in median weekly rent, all properties (%)")
    ax.set_xlim(0, df.growth_pct.max() * 1.45)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    fig.text(0.01, 0.01, "Suburb groups with 30+ new bonds in both years. Source: DFFH Rental Report (CC BY 4.0)",
             color=MUTED, fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT / "suburb_growth_top12.png")


def affordability(con):
    df = con.execute("""
        SELECT lga_name, metro_regional, income_2021, rent_2026_share_of_2021_income AS share
        FROM lga_affordability""").df()
    fig, ax = plt.subplots(figsize=(9, 5.4))
    for group, color in [("Metro", BLUE), ("Regional", ORANGE)]:
        s = df[df.metro_regional == group]
        ax.scatter(s.income_2021, s.share, s=46, color=color, edgecolor="white", linewidth=1.5,
                   label=f"{group} councils", zorder=3)
    ax.axhline(30, color=MUTED, linewidth=1, linestyle="--", zorder=2)
    ax.text(df.income_2021.min(), 29.2, "30% of income: rental stress threshold", ha="left", va="top", color=MUTED, fontsize=9)
    labels = {"Melbourne": (8, 4), "Greater Geelong": (8, -10), "Mount Alexander": (8, 2),
              "Central Goldfields": (8, -2), "Wyndham": (8, -10), "Boroondara": (-8, 8), "Nillumbik": (-8, -12)}
    for _, r in df[df.lga_name.isin(labels)].iterrows():
        dx, dy = labels[r.lga_name]
        ax.annotate(r.lga_name, (r.income_2021, r.share), xytext=(dx, dy), textcoords="offset points",
                    fontsize=9, color=TEXT, ha="left" if dx > 0 else "right")
    ax.set_title("June 2026 rents against 2021 household incomes, by council", loc="left")
    ax.set_xlabel("Median weekly household income, 2021 Census ($)")
    ax.set_ylabel("Median rent (Jun 2026) as % of income")
    style(ax)
    ax.legend(frameon=False, loc="upper right")
    fig.text(0.01, 0.01, "Incomes are 2021 Census values, so 2026 shares overstate current stress. "
             "Sources: DFFH Rental Report; ABS 2021 Census G33 (CC BY 4.0)", color=MUTED, fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT / "affordability_by_council.png")


def main():
    OUT.mkdir(exist_ok=True)
    con = duckdb.connect("warehouse.duckdb", read_only=True)
    trend(con)
    growth(con)
    affordability(con)
    print("charts written to charts/")


if __name__ == "__main__":
    main()
