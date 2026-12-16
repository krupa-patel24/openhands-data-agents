# Chart plan

Written before the charts were drawn, as AGENTS.md step 3 asks.
Column roles come from `column_roles.md`. Sales has a skew of 13.0 and every value is positive.

| # | File | Columns used | Chart type | Why this type |
|---|---|---|---|---|
| 1 | `01_sales_per_line_histogram.png` | Sales (numeric) | Histogram, log scale on x | One numeric measure. The distribution is skewed (13.0 > 3) and all values are positive, so a log scale is used, as the rule requires. |
| 2 | `02_monthly_sales_and_profit.png` | Order Date (date), Sales, Profit (numeric) | Line chart, two stacked panels | Numeric over time with 48 months (24 or more), so the period is the month. Sales and Profit have very different scales, so they get separate panels instead of one axis. |
| 3 | `03_top10_subcategories_by_sales.png` | Sub-Category (category, 17 values), Sales, Profit, line count | Horizontal bar, sorted, top 10 | Numeric by category. Horizontal because the names are long; sorted because the rule asks for it; top 10 because the column has more than 15 values. Margin is a rate, so n per bar is printed. |
| 4 | `04_profit_margin_by_discount_band.png` | Discount Band (ordered category), Profit, Sales, line count | Bar chart, zero baseline, n per bar | A rate (profit margin) by group, so the rule requires the number of rows per group. Bars are sorted by value; because margin falls as discount rises, that order is also the discount order. |
| 5 | `05_numeric_correlation_heatmap.png` | Sales, Quantity, Discount, Profit | Correlation heatmap, lower triangle only | Exactly 4 numeric columns, which is the minimum the rule allows. The duplicate upper half is hidden. |
| 6 | `06_top10_states_by_sales.png` | State (category, 49 values), Sales, line count | Horizontal bar, sorted, top 10 | Numeric by category; State has more than 15 values, so only the top 10 are shown. |

Every chart gets a title that states its message, axis labels with a unit only where the file states
one (it states none), readable font sizes, no 3D and no pie charts.
