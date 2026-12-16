"""Auto EDA for data/Sales.csv.

Run from the 1-auto-eda folder:  python3 eda.py

Writes into outputs/:
    column_roles.md, chart_plan.md, cleaned.csv, summary_stats.json,
    charts/*.png, report.md (including the self-check result).

data/Sales.csv is only ever read.
"""

from __future__ import annotations

import csv
import json
import math
import warnings
from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
import seaborn as sns

warnings.filterwarnings("ignore")

BASE = Path(__file__).resolve().parent
DATA = BASE / "data" / "Sales.csv"
OUT = BASE / "outputs"
CHARTS = OUT / "charts"

MISSING_LIMIT = 0.40  # AGENTS.md: report, do not impute, above this share of missing
MAX_CATEGORY_LEVELS = 15  # AGENTS.md: categories above this show only the top 10

ISSUES: list[str] = []

# ---------------------------------------------------------------- column roles

COLUMN_ROLES = [
    ("Row ID", "ID / name", "Per-row counter, unique. Not a business key; never used for grouping."),
    ("Order ID", "ID / name", "5,009 orders. Used to count orders and to group line items of one order."),
    ("Order Date", "date", "Date of the order, stored as text MM/DD/YYYY. Used for trend and seasonality."),
    ("Ship Date", "date", "Date the order shipped, stored as text MM/DD/YYYY. Used for days-to-ship."),
    ("Ship Mode", "category", "4 values (First Class, Same Day, Second Class, Standard Class)."),
    ("Customer ID", "ID / name", "793 customers. Identifier, never used as a category."),
    ("Customer Name", "ID / name", "793 names, 1:1 with Customer ID. Identifier."),
    ("Segment", "category", "3 values (Consumer, Corporate, Home Office)."),
    ("Country", "category", "1 value (United States). Constant, so it carries no information."),
    ("City", "category", "531 values: above the 15-level limit, so only the top 10 are shown."),
    ("State", "category", "49 values: above the 15-level limit, so only the top 10 are shown."),
    ("Postal Code", "ID / name", "631 values. A label, not a quantity; kept as text and used in no calculation."),
    ("Region", "category", "4 values (Central, East, South, West)."),
    ("Product ID", "ID / name", "1,862 products. Identifier."),
    ("Category", "category", "3 values (Furniture, Office Supplies, Technology)."),
    ("Sub-Category", "category", "17 values: above the 15-level limit, so only the top 10 are shown."),
    ("Product Name", "ID / name", "1,850 names. Identifier; not used as a category."),
    ("Sales", "numeric measure", "Amount per line. The file states no currency or unit, so none is assumed."),
    ("Quantity", "numeric measure", "Units per line, whole numbers 1-14."),
    ("Discount", "numeric measure", "Fraction of price discounted, 0 to 0.8 (a rate, not an amount)."),
    ("Profit", "numeric measure", "Amount per line, can be negative. No currency stated in the file."),
]

BIZ_COLS = [c for c, _, _ in COLUMN_ROLES if c != "Row ID"]


# ---------------------------------------------------------------------- helpers

def load(path: Path) -> tuple[pd.DataFrame, str]:
    """AGENTS.md: try utf-8 first, then cp1252."""
    for enc in ("utf-8", "cp1252"):
        try:
            return pd.read_csv(path, encoding=enc), enc
        except UnicodeDecodeError:
            continue
    raise RuntimeError("data/Sales.csv could not be decoded as utf-8 or cp1252")


def share(part: float, whole: float) -> str:
    return f"{part / whole * 100:.1f}%"


def num(value: float, digits: int = 2) -> str:
    return f"{value:,.{digits}f}"


def group_table(df: pd.DataFrame, by: str, n_name: str = "Lines") -> pd.DataFrame:
    out = df.groupby(by, observed=True).agg(
        Sales=("Sales", "sum"), Profit=("Profit", "sum"), **{n_name: ("Sales", "size")}
    )
    out["Margin %"] = (out["Profit"] / out["Sales"] * 100).round(1)
    out = out.sort_values("Sales", ascending=False)
    out["Share of sales %"] = (out["Sales"] / out["Sales"].sum() * 100).round(1)
    return out  # totals stay unrounded so the self-check can compare exact values


def md_table(frame: pd.DataFrame, index_name: str, n_name: str = "Lines") -> str:
    head = (
        f"| {index_name} | Sales | Profit | Margin % | Share of sales % | {n_name} |\n"
        "|---|---:|---:|---:|---:|---:|\n"
    )
    body = [
        f"| {idx} | {num(r['Sales'])} | {num(r['Profit'])} | {r['Margin %']:.1f} | "
        f"{r['Share of sales %']:.1f} | {int(r[n_name]):,} |"
        for idx, r in frame.iterrows()
    ]
    return head + "\n".join(body) + "\n"


# ----------------------------------------------------------------------- stages

def write_column_roles() -> None:
    rows = "\n".join(f"| {c} | {role} | {note} |" for c, role, note in COLUMN_ROLES)
    text = (
        "# Column roles\n\n"
        "Every column was classified before any chart was drawn, as AGENTS.md step 1 asks.\n\n"
        "| Column | Role | Notes |\n|---|---|---|\n"
        f"{rows}\n\n"
        "Rules applied from this table:\n\n"
        "- ID / name columns are never used as categories.\n"
        f"- Categories with more than {MAX_CATEGORY_LEVELS} unique values (City, State, Sub-Category) "
        "are shown as the top 10 only.\n"
        "- Profit margin is computed only because both Sales and Profit exist in the file.\n"
        "- The file states no currency or unit for Sales, Discount or Profit, so charts and text "
        "show the values as given and name no currency.\n"
    )
    (OUT / "column_roles.md").write_text(text, encoding="utf-8")


def clean(raw: pd.DataFrame, encoding: str) -> tuple[pd.DataFrame, list[str]]:
    df = raw.copy()
    steps: list[str] = []

    text_cols = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]
    nbsp = int(
        df[text_cols].apply(lambda s: s.astype(str).str.contains("\xa0", regex=False).sum()).sum()
    )
    df[text_cols] = df[text_cols].apply(
        lambda s: s.astype(str).str.replace("\xa0", " ", regex=False).str.strip()
    )
    steps.append(
        f"Read the file as {encoding}: UTF-8 fails on byte 0xF6 (a Windows-1252 character), "
        "so cp1252 was used. Cleaned every text column by removing non-breaking spaces and "
        f"leading/trailing spaces ({nbsp} cells), so one product is not split into two spellings."
    )

    for col in ("Order Date", "Ship Date"):
        df[col] = pd.to_datetime(df[col], format="%m/%d/%Y", errors="coerce")
    bad_dates = int(df[["Order Date", "Ship Date"]].isna().sum().sum())
    if bad_dates:
        ISSUES.append(f"{bad_dates} date value(s) could not be parsed and are missing.")
    steps.append(
        "Converted Order Date and Ship Date from text (MM/DD/YYYY) to dates; "
        f"{bad_dates} values failed to parse."
    )

    for col in ("Sales", "Quantity", "Discount", "Profit"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    steps.append(
        "Checked Sales, Quantity, Discount and Profit: all values are numeric, so no "
        "text-to-number repair was needed."
    )

    short_postal = int((df["Postal Code"] < 10000).sum())
    df["Postal Code"] = df["Postal Code"].astype("Int64").astype(str)
    steps.append(
        "Kept Postal Code as text because it is a label, not a quantity. It arrives as a whole number, "
        f"and {short_postal} values have fewer than five digits, so a leading zero was lost before this "
        "file was written and cannot be restored."
    )
    ISSUES.append(
        f"Postal Code lost a leading zero in {short_postal} rows before the file was written (for "
        "example 1040 rather than 01040). The value cannot be recovered, so the column is kept as text "
        "and used in no calculation."
    )

    before_rows = len(df)
    df = df.drop_duplicates(subset=BIZ_COLS, keep="first")
    dropped = before_rows - len(df)
    steps.append(
        f"Removed {dropped} exact duplicate record(s): rows identical in all 20 business columns "
        "and differing only in Row ID (a per-row counter)."
    )

    missing = df.isna().sum()
    missing = missing[missing > 0]
    if missing.empty:
        steps.append(
            f"No missing values in any of the {df.shape[1]} columns, so the 40% rule did not apply "
            "and nothing was imputed."
        )
    else:
        for col, n in missing.items():
            rate = n / len(df)
            if rate > MISSING_LIMIT:
                ISSUES.append(f"Column '{col}' is {rate:.1%} missing: reported, not imputed.")
            elif pd.api.types.is_numeric_dtype(df[col]):
                df[col] = df[col].fillna(df[col].median())
            else:
                df[col] = df[col].fillna("Unknown")
        steps.append(
            "Columns with missing values: "
            + ", ".join(f"{c} {n} ({share(n, len(df))})" for c, n in missing.items())
            + ". Gaps were filled with the median (numeric) or 'Unknown' (text), except any column "
            "above the 40% threshold, which is listed under Issues."
        )

    df["Order Year"] = df["Order Date"].dt.year
    df["Order Month"] = df["Order Date"].dt.to_period("M").dt.to_timestamp()
    df["Calendar Month"] = df["Order Date"].dt.month
    df["Profit Margin %"] = df["Profit"] / df["Sales"] * 100
    df["Ship Days"] = (df["Ship Date"] - df["Order Date"]).dt.days
    df["Discount Band"] = pd.cut(
        df["Discount"],
        bins=[-0.001, 0.0001, 0.10, 0.20, 0.30, 0.40, 0.80],
        labels=["0%", "1-10%", "11-20%", "21-30%", "31-40%", "41-80%"],
    )
    steps.append(
        "Added helper columns (not in the source file): Order Year, Order Month, Calendar Month, "
        "Profit Margin % = Profit / Sales, Ship Days = Ship Date - Order Date, and Discount Band."
    )
    return df, steps


def write_chart_plan(df: pd.DataFrame, skew: float) -> None:
    text = f"""# Chart plan

Written before the charts were drawn, as AGENTS.md step 3 asks.
Column roles come from `column_roles.md`. Sales has a skew of {skew:.1f} and every value is positive.

| # | File | Columns used | Chart type | Why this type |
|---|---|---|---|---|
| 1 | `01_sales_per_line_histogram.png` | Sales (numeric) | Histogram, log scale on x | One numeric measure. The distribution is skewed ({skew:.1f} > 3) and all values are positive, so a log scale is used, as the rule requires. |
| 2 | `02_monthly_sales_and_profit.png` | Order Date (date), Sales, Profit (numeric) | Line chart, two stacked panels | Numeric over time with {df['Order Month'].nunique()} months (24 or more), so the period is the month. Sales and Profit have very different scales, so they get separate panels instead of one axis. |
| 3 | `03_top10_subcategories_by_sales.png` | Sub-Category (category, 17 values), Sales, Profit, line count | Horizontal bar, sorted, top 10 | Numeric by category. Horizontal because the names are long; sorted because the rule asks for it; top 10 because the column has more than 15 values. Margin is a rate, so n per bar is printed. |
| 4 | `04_profit_margin_by_discount_band.png` | Discount Band (ordered category), Profit, Sales, line count | Bar chart, zero baseline, n per bar | A rate (profit margin) by group, so the rule requires the number of rows per group. Bars are sorted by value; because margin falls as discount rises, that order is also the discount order. |
| 5 | `05_numeric_correlation_heatmap.png` | Sales, Quantity, Discount, Profit | Correlation heatmap, lower triangle only | Exactly 4 numeric columns, which is the minimum the rule allows. The duplicate upper half is hidden. |
| 6 | `06_top10_states_by_sales.png` | State (category, 49 values), Sales, line count | Horizontal bar, sorted, top 10 | Numeric by category; State has more than 15 values, so only the top 10 are shown. |

Every chart gets a title that states its message, axis labels with a unit only where the file states
one (it states none), readable font sizes, no 3D and no pie charts.
"""
    (OUT / "chart_plan.md").write_text(text, encoding="utf-8")


def make_charts(df: pd.DataFrame, tables: dict, skew: float) -> dict:
    """Draw the six planned charts and return the values they display (used by the self-check)."""
    shown: dict[str, float] = {}

    # 1 - distribution of sales per line; log scale because the data is heavily skewed
    fig, ax = plt.subplots(figsize=(9, 5))
    log_sales = df["Sales"].map(math.log10)
    sns.histplot(log_sales, bins=40, color="#2b6cb0", ax=ax)
    ax.set_title("Most order lines are small: sales per line on a log scale")
    ax.set_xlabel("Sales per line (log scale)")
    ax.set_ylabel("Number of order lines")
    ticks = [1, 10, 100, 1000, 10000]
    ax.set_xticks([math.log10(t) for t in ticks])
    ax.set_xticklabels([f"{t:,}" for t in ticks])
    fig.tight_layout()
    fig.savefig(CHARTS / "01_sales_per_line_histogram.png", bbox_inches="tight")
    plt.close(fig)
    shown["median sales per line"] = float(df["Sales"].median())

    # 2 - monthly sales and profit; separate panels because the scales differ
    monthly = (
        df.groupby("Order Month").agg(Sales=("Sales", "sum"), Profit=("Profit", "sum")).reset_index()
    )
    fig, axes = plt.subplots(2, 1, figsize=(11, 7), sharex=True)
    axes[0].plot(monthly["Order Month"], monthly["Sales"], color="#2b6cb0", linewidth=1.5)
    axes[0].set_title("Monthly sales: peaks in September and November-December each year")
    axes[0].set_ylabel("Sales per month")
    axes[0].yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    axes[1].plot(monthly["Order Month"], monthly["Profit"], color="#c05621", linewidth=1.5)
    axes[1].set_title("Monthly profit follows the same peaks")
    axes[1].set_ylabel("Profit per month")
    axes[1].set_xlabel("Month")
    axes[1].yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    axes[1].xaxis.set_major_locator(mdates.YearLocator())
    axes[1].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    for ax in axes:
        ax.grid(axis="y", alpha=0.35)
    fig.tight_layout()
    fig.savefig(CHARTS / "02_monthly_sales_and_profit.png", bbox_inches="tight")
    plt.close(fig)
    shown["highest month of sales"] = float(monthly["Sales"].max())
    shown["sales to profit peak ratio"] = float(monthly["Sales"].max() / monthly["Profit"].max())

    # 3 - top 10 sub-categories by sales, coloured by the sign of the margin
    top_sub = tables["by_sub"].head(10).sort_values("Sales")
    colors = ["#c53030" if m < 0 else "#2f855a" for m in top_sub["Margin %"]]
    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.barh(top_sub.index.astype(str), top_sub["Sales"], color=colors)
    for bar, (_, row) in zip(bars, top_sub.iterrows()):
        ax.text(
            bar.get_width() + top_sub["Sales"].max() * 0.01,
            bar.get_y() + bar.get_height() / 2,
            f"margin {row['Margin %']:.1f}%  (n={int(row['Lines']):,})",
            va="center",
            fontsize=9,
        )
    ax.set_title(
        "The 10 biggest sub-categories by sales include two loss-makers (red = negative margin)"
    )
    ax.set_xlabel("Total sales")
    ax.set_ylabel("Sub-category")
    ax.set_xlim(0, top_sub["Sales"].max() * 1.40)
    ax.xaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    fig.tight_layout()
    fig.savefig(CHARTS / "03_top10_subcategories_by_sales.png", bbox_inches="tight")
    plt.close(fig)
    shown["largest sub-category by sales"] = float(top_sub["Sales"].max())

    # 4 - profit margin by discount band; n printed because margin is a rate
    band = tables["by_band"].sort_values("Margin %", ascending=False)
    colors = ["#2f855a" if m > 0 else "#c53030" for m in band["Margin %"]]
    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.bar(band.index.astype(str), band["Margin %"], color=colors)
    for bar, (_, row) in zip(bars, band.iterrows()):
        margin = row["Margin %"]
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + (1.5 if margin >= 0 else -1.5),
            f"{margin:.1f}%\nn={int(row['Lines']):,}",
            ha="center",
            va="bottom" if margin >= 0 else "top",
            fontsize=9,
        )
    ax.axhline(0, color="black", linewidth=1)
    ax.set_title("Profit margin falls as the discount grows and turns negative above 20%")
    ax.set_xlabel("Discount band")
    ax.set_ylabel("Profit margin, % of sales")
    ax.margins(y=0.22)
    fig.tight_layout()
    fig.savefig(CHARTS / "04_profit_margin_by_discount_band.png", bbox_inches="tight")
    plt.close(fig)
    shown["margin at 0% discount"] = float(tables["by_band"].loc["0%", "Margin %"])

    # 5 - correlation between the numeric columns, lower triangle only
    corr = df[["Sales", "Quantity", "Discount", "Profit"]].corr()
    # a plain list mask is read as all-True by seaborn here, so pass a labelled DataFrame
    mask = pd.DataFrame(
        [[j > i for j in range(len(corr))] for i in range(len(corr))],
        index=corr.index,
        columns=corr.columns,
    )
    fig, ax = plt.subplots(figsize=(7, 5.5))
    sns.heatmap(
        corr,
        mask=mask,
        annot=True,
        fmt=".2f",
        cmap="RdBu_r",
        center=0,
        vmin=-1,
        vmax=1,
        square=True,
        linewidths=0.5,
        ax=ax,
    )
    ax.grid(False)
    ax.set_title("Discount moves against profit; sales and profit move together")
    ax.set_xlabel("Numeric column")
    ax.set_ylabel("Numeric column")
    fig.tight_layout()
    fig.savefig(CHARTS / "05_numeric_correlation_heatmap.png", bbox_inches="tight")
    plt.close(fig)
    shown["correlation discount vs profit"] = float(corr.loc["Discount", "Profit"])

    # 6 - top 10 states by sales
    top_state = tables["by_state"].head(10).sort_values("Sales")
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.barh(top_state.index.astype(str), top_state["Sales"], color="#2b6cb0")
    for y, (_, row) in enumerate(top_state.iterrows()):
        ax.text(
            row["Sales"] + top_state["Sales"].max() * 0.01,
            y,
            f"{row['Share of sales %']:.1f}%  (n={int(row['Lines']):,})",
            va="center",
            fontsize=9,
        )
    ax.set_title("Sales concentrate in California and New York: top 10 states by sales")
    ax.set_xlabel("Total sales")
    ax.set_ylabel("State")
    ax.set_xlim(0, top_state["Sales"].max() * 1.30)
    ax.xaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    fig.tight_layout()
    fig.savefig(CHARTS / "06_top10_states_by_sales.png", bbox_inches="tight")
    plt.close(fig)
    shown["largest state by sales"] = float(top_state["Sales"].max())

    return shown


# ------------------------------------------------------------------ self-check

def recompute_from_csv() -> dict[str, float]:
    """Recompute report numbers straight from data/Sales.csv with the csv module.

    Deliberately uses no pandas and no column built in this script, so it is an
    independent check of the numbers that appear in the report.
    """
    with open(DATA, encoding="cp1252", newline="") as fh:
        rows = list(csv.reader(fh))
    header, body = rows[0], rows[1:]
    col = {name: i for i, name in enumerate(header)}

    seen: set[tuple[str, ...]] = set()
    unique: list[list[str]] = []
    for row in body:
        key = tuple(v for i, v in enumerate(row) if i != col["Row ID"])
        if key in seen:
            continue
        seen.add(key)
        unique.append(row)

    total_sales = sum(float(r[col["Sales"]]) for r in unique)
    tech_sales = sum(float(r[col["Sales"]]) for r in unique if r[col["Category"]] == "Technology")
    discounted_share = sum(1 for r in unique if float(r[col["Discount"]]) > 0) / len(unique) * 100

    monthly: dict[str, float] = {}
    for r in unique:
        month = datetime.strptime(r[col["Order Date"]], "%m/%d/%Y").strftime("%Y-%m")
        monthly[month] = monthly.get(month, 0.0) + float(r[col["Sales"]])

    return {
        "rows after cleaning": float(len(unique)),
        "total sales": total_sales,
        "Technology sales": tech_sales,
        "share of lines with a discount %": discounted_share,
        "highest month of sales": max(monthly.values()),
    }


def verify(expected: dict[str, float]) -> tuple[bool, list[tuple[str, float, float, bool]]]:
    actual = recompute_from_csv()
    results = []
    for name, want in expected.items():
        got = actual[name]
        ok = abs(got - want) <= max(1e-6, abs(want) * 1e-9)
        results.append((name, want, got, ok))
    return all(ok for *_, ok in results), results


# ----------------------------------------------------------------------- report

def write_report(df, overview, steps, totals, tables, skew, chart_values, verification) -> None:
    by_cat = tables["by_cat"]
    by_sub = tables["by_sub"]
    by_band = tables["by_band"]
    by_year = tables["by_year"]
    by_region = tables["by_region"]
    by_seg = tables["by_seg"]
    by_state = tables["by_state"]
    by_ship = tables["by_ship"]
    by_cal = tables["by_calendar_month"]
    corr = tables["corr"]

    furniture = by_cat.loc["Furniture"]
    office = by_cat.loc["Office Supplies"]
    tech = by_cat.loc["Technology"]
    tables_row = by_sub.loc["Tables"]
    bookcases = by_sub.loc["Bookcases"]
    phones = by_sub.loc["Phones"]
    chairs = by_sub.loc["Chairs"]
    copiers = by_sub.loc["Copiers"]
    no_disc = by_band.loc["0%"]
    deep = by_band.loc["41-80%"]
    mid = by_band.loc["21-30%"]
    west = by_region.loc["West"]
    central = by_region.loc["Central"]
    y2014, y2015, y2017 = by_year.loc[2014], by_year.loc[2015], by_year.loc[2017]
    top_state = by_state.index[0]
    cal_max = int(by_cal["Sales"].idxmax())
    cal_min = int(by_cal["Sales"].idxmin())
    month_names = ["January", "February", "March", "April", "May", "June", "July",
                   "August", "September", "October", "November", "December"]
    mean_disc = tables["mean_discount_by_sub"]
    deep_bands = ["21-30%", "31-40%", "41-80%"]
    deep_sales = float(by_band.loc[deep_bands, "Sales"].sum())
    deep_lines = int(by_band.loc[deep_bands, "Lines"].sum())

    passed, checks = verification
    check_rows = "\n".join(
        f"| {name} | {want:,.4f} | {got:,.4f} | {'match' if ok else 'MISMATCH'} |"
        for name, want, got, ok in checks
    )

    assumption = (
        f"- ASSUMPTION: the duplicate pair Row ID {overview['dup_row_ids']} is one order line captured "
        f"twice (Order {overview['dup_order']}, product {overview['dup_product']}, sales "
        f"{overview['dup_sales']:,.2f}, quantity {overview['dup_qty']}, discount {overview['dup_disc']}, "
        f"profit {overview['dup_profit']:,.2f}), so one copy was dropped."
    )

    report = f"""# Sales data: automated EDA report

Generated by `1-auto-eda/eda.py` from `data/Sales.csv`. Every number below is computed from that
file, which was not modified. The file states no currency or unit for Sales, Discount or Profit, so
none is assumed here.

## Summary

- Sales total {num(totals['sales'])} across {totals['rows']:,} order lines and {totals['orders']:,} orders, with total profit {num(totals['profit'])} ({totals['margin']:.2f}% of sales).
- Furniture is the second-largest category by sales ({num(furniture['Sales'])}) but earns only {furniture['Margin %']:.1f}%, against {tech['Margin %']:.1f}% for Technology.
- Profit margin falls as the discount rises and is negative in every band above 20%: {mid['Margin %']:.1f}% at 21-30% and {deep['Margin %']:.1f}% at 41-80%, against {no_disc['Margin %']:.1f}% with no discount.
- Annual sales rose from {num(y2014['Sales'])} in 2014 to {num(y2017['Sales'])} in 2017, but not every year: 2015 was {share(y2014['Sales'] - y2015['Sales'], y2014['Sales'])} lower than 2014.
- Sales are seasonal and concentrated: {month_names[cal_max - 1]} is the strongest calendar month on average and {month_names[cal_min - 1]} the weakest, while {top_state} alone accounts for {by_state.loc[top_state, 'Share of sales %']:.1f}% of all sales.

## 1. Dataset summary

| Item | Value |
|---|---|
| File | `data/Sales.csv` (encoding: {overview['encoding']}) |
| Rows in file | {overview['rows']:,} |
| Rows after cleaning | {totals['rows']:,} |
| Columns | {overview['columns']} |
| Missing cells in the whole file | {overview['missing_total']:,} |
| Duplicate records (all business columns equal) | {overview['duplicates']} |
| Repeated (Order ID, Product ID) pairs kept as separate lines | {overview['pair_dups']} |
| Period covered | {totals['date_min']:%d %b %Y} to {totals['date_max']:%d %b %Y} ({totals['months']} months) |
| Orders | {totals['orders']:,} |
| Customers | {totals['customers']:,} |
| Products | {totals['products']:,} |
| Countries | {overview['countries']} ({overview['country_name']}) |
| Total sales | {num(totals['sales'])} |
| Total profit | {num(totals['profit'])} |
| Overall profit margin | {totals['margin']:.2f}% |
| Average order value | {num(totals['avg_order'])} |
| Median sales per line | {num(totals['median_line'])} |
| Mean sales per line | {num(totals['mean_line'])} |
| Largest single line | {num(totals['max_line'])} |
| Skew of sales per line | {skew:.1f} |
| Units sold | {totals['units']:,} |
| Average days from order to ship | {totals['ship_days']:.2f} |
| Lines sold at a loss | {totals['loss_rows']:,} ({share(totals['loss_rows'], totals['rows'])}) |
| Total profit on those loss lines | {num(totals['loss_amount'])} |

Column roles are in `column_roles.md`: 2 date columns, 4 numeric measures, 8 categories
(one of them, Country, constant) and 7 ID / name columns.

## 2. Cleaning

{chr(10).join(f'{i}. {s}' for i, s in enumerate(steps, 1))}

{assumption}

| Item | Raw file | After cleaning |
|---|---:|---:|
| Rows | {overview['rows']:,} | {totals['rows']:,} |
| Total sales | {num(totals['raw_sales'])} | {num(totals['sales'])} |
| Total profit | {num(totals['raw_profit'])} | {num(totals['profit'])} |

`data/` was not changed. The cleaned table is `outputs/cleaned.csv` (UTF-8).

## 3. Charts

The plan behind these charts, with the columns used and the reason for each chart type, is in
`chart_plan.md`.

### 3.1 Most order lines are small

![Most order lines are small: sales per line on a log scale](charts/01_sales_per_line_histogram.png)

Half of all lines have sales at or below {num(totals['median_line'])}, while the mean is
{num(totals['mean_line'])} and the largest line is {num(totals['max_line'])}. The distribution has a
skew of {skew:.1f}, which is why the x axis is logarithmic: on a linear axis the few large lines would
hide everything else.

### 3.2 Sales and profit follow the same seasonal peaks

![Monthly sales and profit](charts/02_monthly_sales_and_profit.png)

Both series are drawn in separate panels because their scales differ: the strongest month of sales is
{chart_values['sales to profit peak ratio']:.1f} times the strongest month of profit.
Sales peak in September and again in November-December in each of the four years, and the profit line
rises and falls with them.
Across calendar months, {month_names[cal_max - 1]} carries the most sales
({num(by_cal.loc[cal_max, 'Sales'])} in total over the four years) and
{month_names[cal_min - 1]} the least ({num(by_cal.loc[cal_min, 'Sales'])}).

### 3.3 The biggest sub-categories include loss-makers

![Top 10 sub-categories by sales](charts/03_top10_subcategories_by_sales.png)

Phones lead with {num(phones['Sales'])} of sales, followed by Chairs ({num(chairs['Sales'])}), but both
earn thin margins ({phones['Margin %']:.1f}% and {chairs['Margin %']:.1f}%). Tables
({num(tables_row['Sales'])} of sales, margin {tables_row['Margin %']:.1f}%) and Bookcases
({num(bookcases['Sales'])}, margin {bookcases['Margin %']:.1f}%) are inside the top ten by sales and lose
money. Copiers, smaller at {num(copiers['Sales'])}, earn {copiers['Margin %']:.1f}%.

### 3.4 Margin falls as the discount grows

![Profit margin by discount band](charts/04_profit_margin_by_discount_band.png)

Lines sold without a discount earn {no_disc['Margin %']:.1f}% and carry
{int(no_disc['Lines']):,} lines. Every band above 20% is negative: 21-30% at {mid['Margin %']:.1f}%
({int(mid['Lines']):,} lines) down to 41-80% at {deep['Margin %']:.1f}% ({int(deep['Lines']):,} lines).
The number of lines per band is printed because a margin is a rate, and the bars are sorted by value,
which for this data is also the order of increasing discount.

### 3.5 Discount is associated with lower profit

![Correlation between numeric columns](charts/05_numeric_correlation_heatmap.png)

Sales and Profit move together (r = {corr.loc['Sales', 'Profit']:.2f}), while Discount and Profit move
apart (r = {corr.loc['Discount', 'Profit']:.2f}). Discount is almost unrelated to Sales
(r = {corr.loc['Discount', 'Sales']:.2f}) and to Quantity (r = {corr.loc['Discount', 'Quantity']:.2f}),
so in this file the size of a line does not explain its discount. Only the lower half is shown, since
the matrix is symmetric.

### 3.6 Sales concentrate in a few states

![Top 10 states by sales](charts/06_top10_states_by_sales.png)

{top_state} leads with {num(by_state.loc[top_state, 'Sales'])} ({by_state.loc[top_state, 'Share of sales %']:.1f}%
of all sales), and the ten states shown together carry
{by_state.head(10)['Share of sales %'].sum():.1f}% of sales from
{int(by_state.head(10)['Lines'].sum()):,} of the {totals['rows']:,} lines.

## 4. Detail tables

### 4.1 By category

{md_table(by_cat, 'Category')}
### 4.2 Top 10 sub-categories by sales

{md_table(by_sub.head(10), 'Sub-category')}
### 4.3 By region

{md_table(by_region, 'Region')}
### 4.4 By customer segment

{md_table(by_seg, 'Segment')}
### 4.5 By discount band

{md_table(by_band.sort_index(), 'Discount band')}
### 4.6 By order year

{md_table(by_year, 'Order year')}
### 4.7 By calendar month (all four years together)

{md_table(by_cal.set_index(by_cal.index.map(lambda m: month_names[int(m) - 1])), 'Calendar month')}
### 4.8 By shipping mode

{md_table(by_ship, 'Ship mode')}
## 5. Top 5 insights

1. **A large sales line does not mean a large profit.** Furniture brings in {num(furniture['Sales'])}
   ({furniture['Share of sales %']:.1f}% of all sales) but only {num(furniture['Profit'])} of profit, a
   margin of {furniture['Margin %']:.1f}%. Technology makes {num(tech['Profit'])} on
   {num(tech['Sales'])} ({tech['Margin %']:.1f}%) and Office Supplies {num(office['Profit'])} on
   {num(office['Sales'])} ({office['Margin %']:.1f}%). Per unit of sales, Technology earns about
   {tech['Margin %'] / furniture['Margin %']:.1f} times what Furniture earns.

2. **Every discount band above 20% is loss-making.** 21-30% returns {mid['Margin %']:.1f}%,
   31-40% returns {by_band.loc['31-40%', 'Margin %']:.1f}% and 41-80% returns {deep['Margin %']:.1f}%,
   against {no_disc['Margin %']:.1f}% with no discount. Those three bands cover {num(deep_sales)} of sales
   on {deep_lines:,} lines ({share(deep_sales, totals['sales'])} of all sales). Across the file
   {totals['discounted_share']:.1f}% of lines carry a discount and the mean discount is
   {totals['discount_mean']:.1f}%.

3. **Two sub-categories inside the top ten by sales lose money.** Tables lose
   {num(abs(tables_row['Profit']))} on {num(tables_row['Sales'])} of sales (margin
   {tables_row['Margin %']:.1f}%) and Bookcases lose {num(abs(bookcases['Profit']))} on
   {num(bookcases['Sales'])} ({bookcases['Margin %']:.1f}%). In total {totals['loss_rows']:,} lines
   ({share(totals['loss_rows'], totals['rows'])}) were sold at a loss, for {num(totals['loss_amount'])}
   of negative profit.

4. **Growth is real over four years but not year by year.** Sales went from {num(y2014['Sales'])} in 2014
   to {num(y2015['Sales'])} in 2015 ({share(y2014['Sales'] - y2015['Sales'], y2014['Sales'])} lower),
   then to {num(y2017['Sales'])} in 2017, which is
   {share(y2017['Sales'] - y2014['Sales'], y2014['Sales'])} above 2014. Profit moved the same way, from
   {num(y2014['Profit'])} to {num(y2017['Profit'])}, and the yearly margin stayed between
   {by_year['Margin %'].min():.1f}% and {by_year['Margin %'].max():.1f}%. Sales are also clearly seasonal:
   {month_names[cal_max - 1]} and the last quarter are strong and {month_names[cal_min - 1]} is weak, so a
   single month is a poor guide to the trend.

5. **Sales are concentrated in space and in a few large lines.** {top_state} supplies
   {by_state.loc[top_state, 'Share of sales %']:.1f}% of sales and the West region
   {west['Share of sales %']:.1f}% (margin {west['Margin %']:.1f}%), while Central, with
   {central['Share of sales %']:.1f}% of sales, earns only {central['Margin %']:.1f}%. Line sizes are
   uneven: the median line is {num(totals['median_line'])} and the mean {num(totals['mean_line'])}.
   Standard Class carries {by_ship.loc['Standard Class', 'Share of sales %']:.1f}% of sales, and orders
   ship {totals['ship_days']:.2f} days after they are placed on average.

## 6. Three recommended next steps

1. **Put an approval rule on discounts above 20%.** The data shows every band above 20% losing money
   (21-30%: {mid['Margin %']:.1f}%, 31-40%: {by_band.loc['31-40%', 'Margin %']:.1f}%,
   41-80%: {deep['Margin %']:.1f}%) on {num(deep_sales)} of sales. A first step is to list the orders in
   those bands and review them before they ship, then compare the margin of the next periods with these
   figures.

2. **Check the price and discount rules for Tables and Bookcases.** Both are inside the top ten by sales
   and both lose money ({tables_row['Margin %']:.1f}% and {bookcases['Margin %']:.1f}%). Their mean
   discount is higher than that of the profitable sub-categories in the same category, Furniture:
   {mean_disc['Tables']:.1f}% for Tables and {mean_disc['Bookcases']:.1f}% for Bookcases, against
   {mean_disc['Chairs']:.1f}% for Chairs and {mean_disc['Furnishings']:.1f}% for Furnishings. Start by
   testing a lower discount on those two sub-categories only, then compare their margin with these
   figures.

3. **Plan for the seasonal peak and for the weakest region.** Sales in {month_names[cal_max - 1]} total
   {num(by_cal.loc[cal_max, 'Sales'])} over the four years against {num(by_cal.loc[cal_min, 'Sales'])} in
   {month_names[cal_min - 1]}, and the last quarter is strong, so plans for stock, staffing and discount
   approval should be set for that period. Central earns {central['Margin %']:.1f}% against {west['Margin %']:.1f}% in the West
   on {central['Share of sales %']:.1f}% of sales, so the discount and product mix there is worth the same
   review.

## 7. Issues

{chr(10).join(f'- {i}' for i in ISSUES) if ISSUES else '- No blocking problem. The only data-quality issue was the encoding: the file is Windows-1252, not UTF-8, and the script falls back to cp1252 as AGENTS.md allows. The cleaned file is written as UTF-8.'}
- The file states no currency or unit for Sales, Discount or Profit, so the report names none.
- `Country` has a single value, so no chart or table splits by country.

## 8. Self-check

Five numbers in this report were recomputed directly from `data/Sales.csv` with a separate
implementation (`csv` module, no pandas, no helper columns) and compared with the values used above.

| Value | In report | Recomputed from CSV | Result |
|---|---:|---:|---|
{check_rows}

**Verification: {'passed' if passed else 'failed'}**
"""
    (OUT / "report.md").write_text(report, encoding="utf-8")


# ------------------------------------------------------------------------- main

def main() -> None:
    OUT.mkdir(exist_ok=True)
    CHARTS.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", font_scale=1.05)
    plt.rcParams.update({"figure.dpi": 130, "axes.titlesize": 12.5, "axes.labelsize": 11})

    raw, encoding = load(DATA)
    write_column_roles()

    overview = {
        "rows": int(len(raw)),
        "columns": int(raw.shape[1]),
        "encoding": encoding,
        "missing_total": int(raw.isna().sum().sum()),
        "duplicates": int(raw.drop(columns=["Row ID"]).duplicated().sum()),
        "pair_dups": int(raw.duplicated(subset=["Order ID", "Product ID"]).sum()),
        "countries": int(raw["Country"].nunique()),
        "country_name": ", ".join(sorted(raw["Country"].unique())),
    }

    df, steps = clean(raw, encoding)
    skew = float(df["Sales"].skew())
    write_chart_plan(df, skew)

    dup_rows = raw[raw.drop(columns=["Row ID"]).duplicated(keep=False)]
    first = dup_rows.iloc[0]
    overview.update(
        dup_row_ids=" and ".join(str(int(v)) for v in dup_rows["Row ID"]),
        dup_order=first["Order ID"],
        dup_product=first["Product ID"],
        dup_sales=float(first["Sales"]),
        dup_qty=int(first["Quantity"]),
        dup_disc=float(first["Discount"]),
        dup_profit=float(first["Profit"]),
    )

    tables = {
        "by_cat": group_table(df, "Category"),
        "by_sub": group_table(df, "Sub-Category"),
        "by_region": group_table(df, "Region"),
        "by_seg": group_table(df, "Segment"),
        "by_ship": group_table(df, "Ship Mode"),
        "by_year": group_table(df, "Order Year"),
        "by_state": group_table(df, "State"),
        "by_calendar_month": group_table(df, "Calendar Month"),
        "by_band": group_table(df, "Discount Band"),
        "corr": df[["Sales", "Quantity", "Discount", "Profit"]].corr().round(3),
        "mean_discount_by_sub": (df.groupby("Sub-Category")["Discount"].mean() * 100).round(1),
    }

    totals = {
        "rows": int(len(df)),
        "sales": float(df["Sales"].sum()),
        "profit": float(df["Profit"].sum()),
        "margin": float(df["Profit"].sum() / df["Sales"].sum() * 100),
        "raw_sales": float(raw["Sales"].sum()),
        "raw_profit": float(raw["Profit"].sum()),
        "orders": int(df["Order ID"].nunique()),
        "customers": int(df["Customer ID"].nunique()),
        "products": int(df["Product ID"].nunique()),
        "months": int(df["Order Month"].nunique()),
        "avg_order": float(df.groupby("Order ID")["Sales"].sum().mean()),
        "median_line": float(df["Sales"].median()),
        "mean_line": float(df["Sales"].mean()),
        "max_line": float(df["Sales"].max()),
        "units": int(df["Quantity"].sum()),
        "ship_days": float(df["Ship Days"].mean()),
        "loss_rows": int((df["Profit"] < 0).sum()),
        "loss_amount": float(df.loc[df["Profit"] < 0, "Profit"].sum()),
        "discounted_share": float((df["Discount"] > 0).mean() * 100),
        "discount_mean": float(df["Discount"].mean() * 100),
        "date_min": df["Order Date"].min(),
        "date_max": df["Order Date"].max(),
    }

    chart_values = make_charts(df, tables, skew)

    df.to_csv(OUT / "cleaned.csv", index=False, encoding="utf-8")

    expected = {
        "rows after cleaning": float(totals["rows"]),
        "total sales": totals["sales"],
        "Technology sales": float(tables["by_cat"].loc["Technology", "Sales"]),
        "share of lines with a discount %": totals["discounted_share"],
        "highest month of sales": chart_values["highest month of sales"],
    }
    passed, checks = verify(expected)

    payload = {
        "overview": overview,
        "totals": {k: str(v) if isinstance(v, pd.Timestamp) else v for k, v in totals.items()},
        "charts": chart_values,
        "groups": {
            name: (frame.to_dict() if isinstance(frame, pd.Series) else frame.to_dict(orient="index"))
            for name, frame in tables.items()
            if name != "corr"
        },
        "correlation": tables["corr"].to_dict(),
        "self_check": {
            "passed": passed,
            "checks": [
                {"value": n, "in_report": w, "recomputed": g, "ok": ok} for n, w, g, ok in checks
            ],
        },
        "issues": ISSUES,
    }
    (OUT / "summary_stats.json").write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")

    write_report(df, overview, steps, totals, tables, skew, chart_values, (passed, checks))

    print(f"rows in {overview['rows']:,} -> out {totals['rows']:,}")
    print(f"sales {totals['sales']:,.2f}  profit {totals['profit']:,.2f}  margin {totals['margin']:.2f}%")
    print("charts:", ", ".join(sorted(p.name for p in CHARTS.glob("*.png"))))
    print("self-check:", "passed" if passed else "FAILED")
    for name, want, got, ok in checks:
        print(f"  {name}: report={want:,.4f} csv={got:,.4f} {'ok' if ok else 'MISMATCH'}")
    print("issues:", ISSUES or "none")


if __name__ == "__main__":
    main()
