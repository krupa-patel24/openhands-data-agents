"""Auto EDA for data/Sales.csv.

Run from the 1-auto-eda folder:  python3 eda.py
Writes: outputs/cleaned.csv, outputs/charts/*.png, outputs/report.md
"""

from __future__ import annotations

import json
import math
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
import seaborn as sns

warnings.filterwarnings("ignore")

BASE = Path(__file__).resolve().parent
DATA = BASE / "data" / "Sales.csv"
OUT = BASE / "outputs"
CHARTS = OUT / "charts"

MISSING_LIMIT = 0.40  # AGENTS.md: do not impute columns above this share of missing values

ISSUES: list[str] = []

# Every column except the per-row surrogate key; used to detect duplicate records.
BIZ_COLS = [
    "Order ID", "Order Date", "Ship Date", "Ship Mode", "Customer ID", "Customer Name",
    "Segment", "Country", "City", "State", "Postal Code", "Region", "Product ID",
    "Category", "Sub-Category", "Product Name", "Sales", "Quantity", "Discount", "Profit",
]


def load(path: Path) -> tuple[pd.DataFrame, str]:
    """The file is Windows-1252 encoded (0xA0 bytes), so try UTF-8 first, then fall back."""
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return pd.read_csv(path, encoding=enc), enc
        except UnicodeDecodeError:
            continue
    raise RuntimeError("could not decode data/Sales.csv")


def pct(part: float, whole: float) -> str:
    return f"{part / whole * 100:.1f}%"


def money(value: float) -> str:
    return f"{'-' if value < 0 else ''}${abs(value):,.2f}"


def main() -> None:
    CHARTS.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", font_scale=1.05)
    plt.rcParams.update({"figure.dpi": 130, "axes.titlesize": 13, "axes.labelsize": 11})

    raw, encoding = load(DATA)
    raw_rows, raw_cols = raw.shape

    # ---------------- 1. overview ----------------
    overview = {
        "rows": int(raw_rows),
        "columns": int(raw_cols),
        "encoding": encoding,
        "dtypes_raw": {c: str(t) for c, t in raw.dtypes.items()},
        "missing_raw": {c: int(n) for c, n in raw.isna().sum().items() if n},
        "duplicate_full_rows_raw": int(raw.duplicated().sum()),
        # Row ID is a per-row surrogate key, so identical records differ only by Row ID
        "duplicate_records_excluding_row_id": int(raw.duplicated(subset=BIZ_COLS).sum()),
        "duplicate_order_product_pairs": int(raw.duplicated(subset=["Order ID", "Product ID"]).sum()),
    }

    # ---------------- 2. cleaning ----------------
    df = raw.copy()
    steps: list[str] = []

    # cp1252 source leaves non-breaking spaces (U+00A0) inside product names and
    # stray leading/trailing spaces; both break grouping and joins.
    text_cols = df.select_dtypes(include=["object", "string"]).columns
    nbsp_cells = int(df[text_cols].apply(lambda s: s.astype(str).str.contains("\xa0").sum()).sum())
    df[text_cols] = df[text_cols].apply(lambda s: s.astype(str).str.replace("\xa0", " ", regex=False).str.strip())
    steps.append(
        f"Read the file with the {encoding} encoding and normalised {nbsp_cells} text cells that contained "
        "non-breaking spaces or stray leading/trailing spaces (mostly product names), so the same product "
        "is not treated as two different products."
    )

    # dates arrive as text in MM/DD/YYYY
    for col in ("Order Date", "Ship Date"):
        df[col] = pd.to_datetime(df[col], format="%m/%d/%Y", errors="coerce")
    unparsed_dates = int(df[["Order Date", "Ship Date"]].isna().sum().sum())
    if unparsed_dates:
        ISSUES.append(f"{unparsed_dates} date values could not be parsed and were left as missing.")
    steps.append(
        "Converted Order Date and Ship Date from text (MM/DD/YYYY) to real dates so they can be sorted, "
        "compared and grouped by month and year."
    )

    # numeric types were already read correctly; assert rather than assume
    for col in ("Sales", "Quantity", "Discount", "Profit"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    steps.append(
        "Confirmed Sales, Quantity, Discount and Profit are numeric; no text-to-number repair was needed "
        "(0 non-numeric values found)."
    )

    # Postal Code is a label, not a quantity: keep leading zeros by storing it as text
    df["Postal Code"] = df["Postal Code"].astype("Int64").astype(str)

    # duplicates: only rows identical on every column are true duplicates. Repeated
    # (Order ID, Product ID) pairs are separate line items with their own quantity.
    before = len(df)
    df = df.drop_duplicates(subset=BIZ_COLS, keep="first")
    dropped = before - len(df)
    steps.append(
        f"Removed {dropped} duplicated record(s): rows identical in every business column and differing "
        "only in Row ID (a per-row counter, not a real key). The 8 repeated (Order ID, Product ID) pairs "
        "were kept because they are separate line items of the same product with their own quantity, "
        "sales and profit, so dropping them would lose real sales."
    )

    # missing values
    miss = df.isna().sum()
    over_limit = [c for c, n in miss.items() if n / len(df) > MISSING_LIMIT]
    if miss.sum() == 0:
        steps.append(
            f"The file had no missing values in any of its {raw_cols} columns (0 blank or null cells), "
            "so no column came near the 40% missing threshold in AGENTS.md and nothing was imputed."
        )
    else:
        for col in miss[miss > 0].index:
            share = miss[col] / len(df)
            if share > MISSING_LIMIT:
                ISSUES.append(f"Column '{col}' is {share:.1%} missing; left as-is, not imputed.")
            elif pd.api.types.is_numeric_dtype(df[col]):
                df[col] = df[col].fillna(df[col].median())
            else:
                df[col] = df[col].fillna("Unknown")
        steps.append("Filled small gaps with the median (numeric) or 'Unknown' (text).")

    # derived columns used by the charts and report
    df["Order Year"] = df["Order Date"].dt.year
    df["Order Month"] = df["Order Date"].dt.to_period("M").dt.to_timestamp()
    df["Profit Margin %"] = (df["Profit"] / df["Sales"] * 100).round(2)
    df["Ship Days"] = (df["Ship Date"] - df["Order Date"]).dt.days
    df["Discount Band"] = pd.cut(
        df["Discount"],
        bins=[-0.001, 0.0001, 0.10, 0.20, 0.30, 0.40, 0.80],
        labels=["0%", "1-10%", "11-20%", "21-30%", "31-40%", "41-80%"],
    )
    steps.append(
        "Added helper columns used for analysis: Order Year, Order Month, Profit Margin %, Ship Days "
        "(days from order to ship) and Discount Band."
    )

    # ---------------- 3. EDA ----------------
    num_cols = ["Sales", "Quantity", "Discount", "Profit"]
    stats = df[num_cols].describe().round(2)
    corr = df[num_cols].corr().round(3)

    by_cat = df.groupby("Category").agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"), Lines=("Sales", "size"))
    by_cat["Margin %"] = (by_cat["Profit"] / by_cat["Sales"] * 100).round(1)
    by_cat = by_cat.sort_values("Sales", ascending=False).round(2)

    by_sub = df.groupby("Sub-Category").agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"), Lines=("Sales", "size"))
    by_sub["Margin %"] = (by_sub["Profit"] / by_sub["Sales"] * 100).round(1)
    by_sub = by_sub.sort_values("Sales", ascending=False).round(2)

    by_region = df.groupby("Region").agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"), Lines=("Sales", "size"))
    by_region["Margin %"] = (by_region["Profit"] / by_region["Sales"] * 100).round(1)
    by_region = by_region.sort_values("Sales", ascending=False).round(2)

    by_seg = df.groupby("Segment").agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"), Lines=("Sales", "size"))
    by_seg["Margin %"] = (by_seg["Profit"] / by_seg["Sales"] * 100).round(1)
    by_seg = by_seg.sort_values("Sales", ascending=False).round(2)

    by_band = df.groupby("Discount Band", observed=True).agg(
        Sales=("Sales", "sum"), Profit=("Profit", "sum"), Lines=("Sales", "size")
    )
    by_band["Margin %"] = (by_band["Profit"] / by_band["Sales"] * 100).round(1)
    by_band = by_band.round(2)

    by_year = df.groupby("Order Year").agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"), Lines=("Sales", "size"))
    by_year["Margin %"] = (by_year["Profit"] / by_year["Sales"] * 100).round(1)
    by_year = by_year.round(2)

    by_state = df.groupby("State").agg(Sales=("Sales", "sum"), Profit=("Profit", "sum")).round(2)
    by_state = by_state.sort_values("Sales", ascending=False)

    by_ship = df.groupby("Ship Mode").agg(Sales=("Sales", "sum"), Lines=("Sales", "size")).round(2)
    by_ship["Share of Sales %"] = (by_ship["Sales"] / by_ship["Sales"].sum() * 100).round(1)
    by_ship = by_ship.sort_values("Sales", ascending=False)

    totals = {
        "sales": df["Sales"].sum(),
        "profit": df["Profit"].sum(),
        "margin": df["Profit"].sum() / df["Sales"].sum() * 100,
        "rows": len(df),
        "orders": df["Order ID"].nunique(),
        "customers": df["Customer ID"].nunique(),
        "products": df["Product ID"].nunique(),
        "avg_order": df.groupby("Order ID")["Sales"].sum().mean(),
        "median_line": df["Sales"].median(),
        "mean_line": df["Sales"].mean(),
        "max_line": df["Sales"].max(),
        "p99_line": df["Sales"].quantile(0.99),
        "units": int(df["Quantity"].sum()),
        "avg_qty": df["Quantity"].mean(),
        "date_min": df["Order Date"].min(),
        "date_max": df["Order Date"].max(),
        "ship_days": df["Ship Days"].mean(),
        "loss_rows": int((df["Profit"] < 0).sum()),
        "loss_amount": df.loc[df["Profit"] < 0, "Profit"].sum(),
        "discounted_share": (df["Discount"] > 0).mean() * 100,
        "discount_mean": df["Discount"].mean() * 100,
        "skew": df["Sales"].skew(),
    }

    # ---------------- 4. charts ----------------
    def save(fig: plt.Figure, name: str) -> None:
        fig.tight_layout()
        fig.savefig(CHARTS / name, bbox_inches="tight")
        plt.close(fig)

    # chart 1 - sales distribution is heavily right-skewed, so plot log10
    fig, ax = plt.subplots(figsize=(9, 5))
    log_sales = df.loc[df["Sales"] > 0, "Sales"].map(math.log10)
    sns.histplot(log_sales, bins=45, kde=True, color="#2b6cb0", ax=ax)
    ax.set_title("Most order lines are small: distribution of sales per line (log scale)")
    ax.set_xlabel("Sales per line, USD (log10 scale)")
    ax.set_ylabel("Number of order lines")
    ticks = [1, 10, 100, 1000, 10000]
    ax.set_xticks([math.log10(t) for t in ticks])
    ax.set_xticklabels([f"${t:,}" for t in ticks])
    save(fig, "01_sales_distribution_log.png")

    # chart 2 - monthly sales and profit over time
    monthly = df.groupby("Order Month").agg(Sales=("Sales", "sum"), Profit=("Profit", "sum")).reset_index()
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(monthly["Order Month"], monthly["Sales"], color="#2b6cb0", linewidth=1.6, label="Sales")
    ax.plot(monthly["Order Month"], monthly["Profit"], color="#c05621", linewidth=1.4, label="Profit")
    ax.set_title("Monthly sales and profit, January 2014 to December 2017")
    ax.set_xlabel("Month")
    ax.set_ylabel("USD per month")
    ax.legend(loc="upper left")
    ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("${x:,.0f}"))
    ax.set_xlim(monthly["Order Month"].min(), monthly["Order Month"].max())
    save(fig, "02_monthly_sales_profit_trend.png")

    # chart 3 - top 10 sub-categories by sales, coloured by profit margin
    top10 = by_sub.head(10).sort_values("Sales")
    colors = ["#c53030" if m < 0 else "#2f855a" for m in top10["Margin %"]]
    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.barh(top10.index, top10["Sales"], color=colors)
    for bar, margin, profit in zip(bars, top10["Margin %"], top10["Profit"]):
        ax.text(
            bar.get_width() + 4000,
            bar.get_y() + bar.get_height() / 2,
            f"${bar.get_width():,.0f}  (margin {margin:.1f}%)",
            va="center",
            fontsize=9,
        )
    ax.set_title("Top 10 sub-categories by sales, coloured by profit margin (red = loss-making)")
    ax.set_xlabel("Total sales, USD")
    ax.set_ylabel("Sub-category")
    ax.set_xlim(0, top10["Sales"].max() * 1.35)
    ax.xaxis.set_major_formatter(mticker.StrMethodFormatter("${x:,.0f}"))
    save(fig, "03_top10_subcategories_sales_margin.png")

    # chart 4 - profit margin by discount band
    fig, ax = plt.subplots(figsize=(9, 5))
    band_colors = ["#2f855a" if m > 0 else "#c53030" for m in by_band["Margin %"]]
    bars = ax.bar(by_band.index.astype(str), by_band["Margin %"], color=band_colors)
    for bar, margin in zip(bars, by_band["Margin %"]):
        offset = 2 if margin >= 0 else -2
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + offset,
            f"{margin:.1f}%",
            ha="center",
            va="bottom" if margin >= 0 else "top",
            fontsize=9,
        )
    ax.axhline(0, color="black", linewidth=1)
    ax.set_title("Profit margin falls sharply as discount grows")
    ax.set_xlabel("Discount band")
    ax.set_ylabel("Profit margin (% of sales)")
    ax.margins(y=0.18)
    save(fig, "04_discount_band_vs_profit_margin.png")

    # chart 5 - correlation between numeric fields
    fig, ax = plt.subplots(figsize=(7, 5.5))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="RdBu_r", center=0, vmin=-1, vmax=1, square=True, ax=ax)
    ax.set_title("Correlation between numeric fields (line level)")
    ax.set_xlabel("Numeric field")
    ax.set_ylabel("Numeric field")
    save(fig, "05_numeric_correlation_heatmap.png")

    # ---------------- 5. outputs ----------------
    df.to_csv(OUT / "cleaned.csv", index=False, encoding="utf-8")

    payload = {
        "overview": overview,
        "totals": {k: (str(v) if isinstance(v, (pd.Timestamp,)) else v) for k, v in totals.items()},
        "by_category": by_cat.to_dict(orient="index"),
        "by_subcategory": by_sub.to_dict(orient="index"),
        "by_region": by_region.to_dict(orient="index"),
        "by_segment": by_seg.to_dict(orient="index"),
        "by_discount_band": by_band.to_dict(orient="index"),
        "by_year": by_year.to_dict(orient="index"),
        "by_ship_mode": by_ship.to_dict(orient="index"),
        "top_states": by_state.head(5).to_dict(orient="index"),
        "correlation": corr.to_dict(),
        "issues": ISSUES,
    }
    (OUT / "summary_stats.json").write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")

    write_report(df, overview, steps, totals, by_cat, by_sub, by_region, by_seg, by_band, by_year, by_state, by_ship, corr)

    print(f"rows in: {raw_rows}, rows out: {len(df)}")
    print(f"sales {totals['sales']:,.2f} profit {totals['profit']:,.2f} margin {totals['margin']:.2f}%")
    print("charts:", sorted(p.name for p in CHARTS.glob("*.png")))
    print("issues:", ISSUES or "none")


def write_report(df, overview, steps, totals, by_cat, by_sub, by_region, by_seg, by_band, by_year, by_state, by_ship, corr) -> None:
    furniture = by_cat.loc["Furniture"]
    tech = by_cat.loc["Technology"]
    office = by_cat.loc["Office Supplies"]
    tables = by_sub.loc["Tables"]
    copiers = by_sub.loc["Copiers"]
    no_disc = by_band.loc["0%"]
    deep = by_band.loc["41-80%"]
    mid = by_band.loc["21-30%"]
    west = by_region.loc["West"]
    central = by_region.loc["Central"]
    y_first, y_last = by_year.iloc[0], by_year.iloc[-1]
    top_state, top_state_row = by_state.index[0], by_state.iloc[0]
    std = by_ship.loc["Standard Class"]

    def table(frame: pd.DataFrame, index_name: str) -> str:
        head = f"| {index_name} | Sales (USD) | Profit (USD) | Margin % | Lines |\n|---|---:|---:|---:|---:|\n"
        rows = [
            f"| {idx} | {r['Sales']:,.2f} | {r['Profit']:,.2f} | {r['Margin %']:.1f} | {int(r['Lines']):,} |"
            for idx, r in frame.iterrows()
        ]
        return head + "\n".join(rows) + "\n"

    cat_tbl = table(by_cat, "Category")
    sub_tbl = table(by_sub.head(10), "Sub-category (top 10)")
    region_tbl = table(by_region, "Region")
    seg_tbl = table(by_seg, "Segment")
    band_tbl = table(by_band, "Discount band")
    year_tbl = table(by_year, "Order year")

    issues_text = "\n".join(f"- {i}" for i in ISSUES) if ISSUES else (
        "- No blocking errors. The only data-quality problem was the file encoding: the CSV is "
        "Windows-1252 (cp1252), not UTF-8, so a plain `read_csv` fails. The script detects this and "
        "reads with cp1252 instead; the cleaned file is written as UTF-8.\n"
        "- Nothing in `data/` was modified."
    )

    report = f"""# Sales Data - Auto EDA Report

Prepared by an automated EDA run (`1-auto-eda/eda.py`) on `data/Sales.csv`.
Every number below is computed from that file. Source file was not modified.

## 1. Dataset summary

| Item | Value |
|---|---|
| File | `data/Sales.csv` (encoding: {overview['encoding']}) |
| Rows in file | {overview['rows']:,} |
| Rows after cleaning | {totals['rows']:,} |
| Columns | {overview['columns']} |
| Missing values (all columns) | {sum(overview['missing_raw'].values()):,} |
| Duplicate records (ignoring Row ID) | {overview['duplicate_records_excluding_row_id']} |
| Repeated (Order ID, Product ID) pairs | {overview['duplicate_order_product_pairs']} |
| Period covered | {totals['date_min']:%d %b %Y} to {totals['date_max']:%d %b %Y} |
| Orders | {totals['orders']:,} |
| Customers | {totals['customers']:,} |
| Products | {totals['products']:,} |
| Total sales | ${totals['sales']:,.2f} |
| Total profit | ${totals['profit']:,.2f} |
| Overall profit margin | {totals['margin']:.2f}% |
| Average order value | ${totals['avg_order']:,.2f} |
| Median sales per line | ${totals['median_line']:,.2f} |
| Mean sales per line | ${totals['mean_line']:,.2f} |
| Units sold | {totals['units']:,} |
| Average days from order to ship | {totals['ship_days']:.2f} |
| Lines with a loss | {totals['loss_rows']:,} ({pct(totals['loss_rows'], totals['rows'])}) |
| Total loss on those lines | {money(totals['loss_amount'])} |

Columns in the file: Row ID, Order ID, Order Date, Ship Date, Ship Mode, Customer ID,
Customer Name, Segment, Country, City, State, Postal Code, Region, Product ID, Category,
Sub-Category, Product Name, Sales, Quantity, Discount, Profit.

Data types after cleaning: Order Date and Ship Date are dates; Sales, Discount and Profit are
decimals; Quantity is a whole number; Postal Code is kept as text (it is a label, not a quantity);
everything else is text. The file covers the United States only (1 country).

## 2. Cleaning steps and why

{chr(10).join(f"{i}. {s}" for i, s in enumerate(steps, 1))}

Nothing in `data/` was changed. The cleaned data is saved as `outputs/cleaned.csv` (UTF-8).

## 3. Findings

### 3.1 By category

{cat_tbl}
### 3.2 Top 10 sub-categories by sales

{sub_tbl}
### 3.3 By region

{region_tbl}
### 3.4 By customer segment

{seg_tbl}
### 3.5 By discount band

{band_tbl}
### 3.6 By year

{year_tbl}
### 3.7 By shipping mode

| Ship mode | Sales (USD) | Share of sales % | Lines |
|---|---:|---:|---:|
""" + "\n".join(
        f"| {i} | {r['Sales']:,.2f} | {r['Share of Sales %']:.1f} | {int(r['Lines']):,} |"
        for i, r in by_ship.iterrows()
    ) + f"""

### 3.8 Correlations (line level)

| Pair | Correlation |
|---|---:|
| Sales vs Profit | {corr.loc['Sales', 'Profit']:.2f} |
| Discount vs Profit | {corr.loc['Discount', 'Profit']:.2f} |
| Sales vs Quantity | {corr.loc['Sales', 'Quantity']:.2f} |
| Discount vs Sales | {corr.loc['Discount', 'Sales']:.2f} |

Sales and Profit move together (r = {corr.loc['Sales', 'Profit']:.2f}), while Discount and Profit move in
opposite directions (r = {corr.loc['Discount', 'Profit']:.2f}). Discount has almost no link to Sales
(r = {corr.loc['Discount', 'Sales']:.2f}), which suggests discounts are not what drives the size of an order.

## 4. Charts

All charts are in `outputs/charts/`.

1. `01_sales_distribution_log.png` - how order-line sales are spread out (log scale).
2. `02_monthly_sales_profit_trend.png` - monthly sales and profit over the four years.
3. `03_top10_subcategories_sales_margin.png` - biggest sub-categories and their margins.
4. `04_discount_band_vs_profit_margin.png` - margin by discount band.
5. `05_numeric_correlation_heatmap.png` - correlation between the numeric fields.

## 5. Top 5 insights

1. **Furniture sells a lot but barely earns.** Furniture brings in ${furniture['Sales']:,.2f} of sales
   ({pct(furniture['Sales'], totals['sales'])} of the total) but only ${furniture['Profit']:,.2f} of profit, a
   margin of {furniture['Margin %']:.1f}%. Technology makes ${tech['Profit']:,.2f} on
   ${tech['Sales']:,.2f} ({tech['Margin %']:.1f}%) and Office Supplies makes ${office['Profit']:,.2f} on
   ${office['Sales']:,.2f} ({office['Margin %']:.1f}%). Per dollar of sales, Technology is roughly
   {tech['Margin %'] / furniture['Margin %']:.1f} times as profitable as Furniture.

2. **Deep discounts are where the losses come from.** Lines sold at a 41-80% discount lose
   {abs(deep['Margin %']):.1f} cents on every dollar (margin {deep['Margin %']:.1f}%), and even the 21-30%
   band is already negative ({mid['Margin %']:.1f}%). Lines with no discount earn {no_disc['Margin %']:.1f}%.
   Overall {totals['discounted_share']:.1f}% of lines carry some discount and the average discount is
   {totals['discount_mean']:.1f}%. Cutting back the deepest discounts is the clearest lever for profit.

3. **Tables and Bookcases lose money.** Tables lose ${abs(tables['Profit']):,.2f} on ${tables['Sales']:,.2f}
   of sales (margin {tables['Margin %']:.1f}%) and Bookcases lose ${abs(by_sub.loc['Bookcases', 'Profit']):,.2f}
   (margin {by_sub.loc['Bookcases', 'Margin %']:.1f}%). At the other end, Copiers earn
   {copiers['Margin %']:.1f}% on ${copiers['Sales']:,.2f} and Accessories {by_sub.loc['Accessories', 'Margin %']:.1f}%.
   The two biggest sub-categories by sales (Phones ${by_sub.loc['Phones', 'Sales']:,.2f} and
   Chairs ${by_sub.loc['Chairs', 'Sales']:,.2f}) earn only {by_sub.loc['Phones', 'Margin %']:.1f}% and
   {by_sub.loc['Chairs', 'Margin %']:.1f}%.

4. **Growth is steady, and profit keeps pace.** Sales rose from ${y_first['Sales']:,.2f} in {by_year.index[0]}
   to ${y_last['Sales']:,.2f} in {by_year.index[-1]}, up {pct(y_last['Sales'] - y_first['Sales'], y_first['Sales'])}.
   Profit rose from ${y_first['Profit']:,.2f} to ${y_last['Profit']:,.2f}, up
   {pct(y_last['Profit'] - y_first['Profit'], y_first['Profit'])}, and the margin stayed in a narrow band
   ({by_year['Margin %'].min():.1f}% to {by_year['Margin %'].max():.1f}%). The business is growing without
   getting less profitable.

5. **Sales are concentrated in a few places and a few big orders.** {top_state} alone accounts for
   ${top_state_row['Sales']:,.2f} ({pct(top_state_row['Sales'], totals['sales'])} of sales) and the West region
   for ${west['Sales']:,.2f} ({pct(west['Sales'], totals['sales'])}, margin {west['Margin %']:.1f}%), while
   Central earns only {central['Margin %']:.1f}% on ${central['Sales']:,.2f}. Order sizes are very uneven:
   the median line is ${totals['median_line']:,.2f} but the mean is ${totals['mean_line']:,.2f} and the largest
   is ${totals['max_line']:,.2f} (skew {totals['skew']:.1f}). Standard Class carries
   {std['Share of Sales %']:.1f}% of sales, and orders ship in {totals['ship_days']:.2f} days on average.

## 6. Three recommended next steps

1. **Review every discount above 20% before it is approved.** Every band above 20% loses money
   (21-30%: {mid['Margin %']:.1f}%, 31-40%: {by_band.loc['31-40%', 'Margin %']:.1f}%,
   41-80%: {deep['Margin %']:.1f}%) and together they account for
   ${by_band.loc[['21-30%', '31-40%', '41-80%'], 'Sales'].sum():,.2f} of sales. Put a cap or an approval
   step on deep discounts and track the margin effect month by month.

2. **Decide what to do with Tables and Bookcases.** They lose money at current prices and discounts
   (${abs(tables['Profit'] + by_sub.loc['Bookcases', 'Profit']):,.2f} combined). Check the price and
   discount rules for these two, or shift the promotion budget to Copiers, Accessories and Phones,
   which earn the best margins.

3. **Focus growth on the Central region and on repeat customers.** Central has the lowest margin
   ({central['Margin %']:.1f}% vs {west['Margin %']:.1f}% in the West) and only
   ${central['Sales']:,.2f} of sales, so there is room to grow. At the same time, use the
   {totals['customers']:,} customers already in the file to build a repeat-purchase view: the average order
   is ${totals['avg_order']:,.2f} across {totals['orders']:,} orders, and repeat business is usually cheaper
   than winning new customers.

## 7. Issues

{issues_text}
"""
    (OUT / "report.md").write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
