# Sales Data - Auto EDA Report

Prepared by an automated EDA run (`1-auto-eda/eda.py`) on `data/Sales.csv`.
Every number below is computed from that file. Source file was not modified.

## 1. Dataset summary

| Item | Value |
|---|---|
| File | `data/Sales.csv` (encoding: cp1252) |
| Rows in file | 9,994 |
| Rows after cleaning | 9,993 |
| Columns | 21 |
| Missing values (all columns) | 0 |
| Duplicate records (ignoring Row ID) | 1 |
| Repeated (Order ID, Product ID) pairs | 8 |
| Period covered | 03 Jan 2014 to 30 Dec 2017 |
| Orders | 5,009 |
| Customers | 793 |
| Products | 1,862 |
| Total sales | $2,296,919.49 |
| Total profit | $286,409.08 |
| Overall profit margin | 12.47% |
| Average order value | $458.56 |
| Median sales per line | $54.48 |
| Mean sales per line | $229.85 |
| Units sold | 37,871 |
| Average days from order to ship | 3.96 |
| Lines with a loss | 1,870 (18.7%) |
| Total loss on those lines | -$156,119.23 |

Columns in the file: Row ID, Order ID, Order Date, Ship Date, Ship Mode, Customer ID,
Customer Name, Segment, Country, City, State, Postal Code, Region, Product ID, Category,
Sub-Category, Product Name, Sales, Quantity, Discount, Profit.

Data types after cleaning: Order Date and Ship Date are dates; Sales, Discount and Profit are
decimals; Quantity is a whole number; Postal Code is kept as text (it is a label, not a quantity);
everything else is text. The file covers the United States only (1 country).

## 2. Cleaning steps and why

1. Read the file with the cp1252 encoding and normalised 225 text cells that contained non-breaking spaces or stray leading/trailing spaces (mostly product names), so the same product is not treated as two different products.
2. Converted Order Date and Ship Date from text (MM/DD/YYYY) to real dates so they can be sorted, compared and grouped by month and year.
3. Confirmed Sales, Quantity, Discount and Profit are numeric; no text-to-number repair was needed (0 non-numeric values found).
4. Removed 1 duplicated record(s): rows identical in every business column and differing only in Row ID (a per-row counter, not a real key). The 8 repeated (Order ID, Product ID) pairs were kept because they are separate line items of the same product with their own quantity, sales and profit, so dropping them would lose real sales.
5. The file had no missing values in any of its 21 columns (0 blank or null cells), so no column came near the 40% missing threshold in AGENTS.md and nothing was imputed.
6. Added helper columns used for analysis: Order Year, Order Month, Profit Margin %, Ship Days (days from order to ship) and Discount Band.

Nothing in `data/` was changed. The cleaned data is saved as `outputs/cleaned.csv` (UTF-8).

## 3. Findings

### 3.1 By category

| Category | Sales (USD) | Profit (USD) | Margin % | Lines |
|---|---:|---:|---:|---:|
| Technology | 836,154.03 | 145,454.95 | 17.4 | 1,847 |
| Furniture | 741,718.42 | 18,463.33 | 2.5 | 2,120 |
| Office Supplies | 719,047.03 | 122,490.80 | 17.0 | 6,026 |

### 3.2 Top 10 sub-categories by sales

| Sub-category (top 10) | Sales (USD) | Profit (USD) | Margin % | Lines |
|---|---:|---:|---:|---:|
| Phones | 330,007.05 | 44,515.73 | 13.5 | 889 |
| Chairs | 328,167.73 | 26,602.23 | 8.1 | 616 |
| Storage | 223,843.61 | 21,278.83 | 9.5 | 846 |
| Tables | 206,965.53 | -17,725.48 | -8.6 | 319 |
| Binders | 203,412.73 | 30,221.76 | 14.9 | 1,523 |
| Machines | 189,238.63 | 3,384.76 | 1.8 | 115 |
| Accessories | 167,380.32 | 41,936.64 | 25.1 | 775 |
| Copiers | 149,528.03 | 55,617.82 | 37.2 | 68 |
| Bookcases | 114,880.00 | -3,472.56 | -3.0 | 228 |
| Appliances | 107,532.16 | 18,138.01 | 16.9 | 466 |

### 3.3 By region

| Region | Sales (USD) | Profit (USD) | Margin % | Lines |
|---|---:|---:|---:|---:|
| West | 725,457.82 | 108,418.45 | 14.9 | 3,203 |
| East | 678,499.87 | 91,534.84 | 13.5 | 2,847 |
| Central | 501,239.89 | 39,706.36 | 7.9 | 2,323 |
| South | 391,721.90 | 46,749.43 | 11.9 | 1,620 |

### 3.4 By customer segment

| Segment | Sales (USD) | Profit (USD) | Margin % | Lines |
|---|---:|---:|---:|---:|
| Consumer | 1,161,401.34 | 134,119.21 | 11.5 | 5,191 |
| Corporate | 706,146.37 | 91,979.13 | 13.0 | 3,020 |
| Home Office | 429,371.78 | 60,310.74 | 14.0 | 1,782 |

### 3.5 By discount band

| Discount band | Sales (USD) | Profit (USD) | Margin % | Lines |
|---|---:|---:|---:|---:|
| 0% | 1,087,908.47 | 320,987.60 | 29.5 | 4,798 |
| 1-10% | 54,369.35 | 9,029.18 | 16.6 | 94 |
| 11-20% | 792,152.89 | 91,756.30 | 11.6 | 3,709 |
| 21-30% | 102,945.28 | -10,357.22 | -10.1 | 226 |
| 31-40% | 130,911.24 | -25,448.19 | -19.4 | 233 |
| 41-80% | 128,632.25 | -99,558.59 | -77.4 | 933 |

### 3.6 By year

| Order year | Sales (USD) | Profit (USD) | Margin % | Lines |
|---|---:|---:|---:|---:|
| 2014 | 483,966.13 | 49,556.03 | 10.2 | 1,992 |
| 2015 | 470,532.51 | 61,618.60 | 13.1 | 2,102 |
| 2016 | 609,205.60 | 81,795.17 | 13.4 | 2,587 |
| 2017 | 733,215.26 | 93,439.27 | 12.7 | 3,312 |

### 3.7 By shipping mode

| Ship mode | Sales (USD) | Share of sales % | Lines |
|---|---:|---:|---:|
| Standard Class | 1,357,934.37 | 59.1 | 5,967 |
| Second Class | 459,193.57 | 20.0 | 1,945 |
| First Class | 351,428.42 | 15.3 | 1,538 |
| Same Day | 128,363.12 | 5.6 | 543 |

### 3.8 Correlations (line level)

| Pair | Correlation |
|---|---:|
| Sales vs Profit | 0.48 |
| Discount vs Profit | -0.22 |
| Sales vs Quantity | 0.20 |
| Discount vs Sales | -0.03 |

Sales and Profit move together (r = 0.48), while Discount and Profit move in
opposite directions (r = -0.22). Discount has almost no link to Sales
(r = -0.03), which suggests discounts are not what drives the size of an order.

## 4. Charts

All charts are in `outputs/charts/`.

1. `01_sales_distribution_log.png` - how order-line sales are spread out (log scale).
2. `02_monthly_sales_profit_trend.png` - monthly sales and profit over the four years.
3. `03_top10_subcategories_sales_margin.png` - biggest sub-categories and their margins.
4. `04_discount_band_vs_profit_margin.png` - margin by discount band.
5. `05_numeric_correlation_heatmap.png` - correlation between the numeric fields.

## 5. Top 5 insights

1. **Furniture sells a lot but barely earns.** Furniture brings in $741,718.42 of sales
   (32.3% of the total) but only $18,463.33 of profit, a
   margin of 2.5%. Technology makes $145,454.95 on
   $836,154.03 (17.4%) and Office Supplies makes $122,490.80 on
   $719,047.03 (17.0%). Per dollar of sales, Technology is roughly
   7.0 times as profitable as Furniture.

2. **Deep discounts are where the losses come from.** Lines sold at a 41-80% discount lose
   77.4 cents on every dollar (margin -77.4%), and even the 21-30%
   band is already negative (-10.1%). Lines with no discount earn 29.5%.
   Overall 52.0% of lines carry some discount and the average discount is
   15.6%. Cutting back the deepest discounts is the clearest lever for profit.

3. **Tables and Bookcases lose money.** Tables lose $17,725.48 on $206,965.53
   of sales (margin -8.6%) and Bookcases lose $3,472.56
   (margin -3.0%). At the other end, Copiers earn
   37.2% on $149,528.03 and Accessories 25.1%.
   The two biggest sub-categories by sales (Phones $330,007.05 and
   Chairs $328,167.73) earn only 13.5% and
   8.1%.

4. **Growth is steady, and profit keeps pace.** Sales rose from $483,966.13 in 2014
   to $733,215.26 in 2017, up 51.5%.
   Profit rose from $49,556.03 to $93,439.27, up
   88.6%, and the margin stayed in a narrow band
   (10.2% to 13.4%). The business is growing without
   getting less profitable.

5. **Sales are concentrated in a few places and a few big orders.** California alone accounts for
   $457,687.63 (19.9% of sales) and the West region
   for $725,457.82 (31.6%, margin 14.9%), while
   Central earns only 7.9% on $501,239.89. Order sizes are very uneven:
   the median line is $54.48 but the mean is $229.85 and the largest
   is $22,638.48 (skew 13.0). Standard Class carries
   59.1% of sales, and orders ship in 3.96 days on average.

## 6. Three recommended next steps

1. **Review every discount above 20% before it is approved.** Every band above 20% loses money
   (21-30%: -10.1%, 31-40%: -19.4%,
   41-80%: -77.4%) and together they account for
   $362,488.77 of sales. Put a cap or an approval
   step on deep discounts and track the margin effect month by month.

2. **Decide what to do with Tables and Bookcases.** They lose money at current prices and discounts
   ($21,198.04 combined). Check the price and
   discount rules for these two, or shift the promotion budget to Copiers, Accessories and Phones,
   which earn the best margins.

3. **Focus growth on the Central region and on repeat customers.** Central has the lowest margin
   (7.9% vs 14.9% in the West) and only
   $501,239.89 of sales, so there is room to grow. At the same time, use the
   793 customers already in the file to build a repeat-purchase view: the average order
   is $458.56 across 5,009 orders, and repeat business is usually cheaper
   than winning new customers.

## 7. Issues

- No blocking errors. The only data-quality problem was the file encoding: the CSV is Windows-1252 (cp1252), not UTF-8, so a plain `read_csv` fails. The script detects this and reads with cp1252 instead; the cleaned file is written as UTF-8.
- Nothing in `data/` was modified.
