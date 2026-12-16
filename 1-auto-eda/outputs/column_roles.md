# Column roles

Every column was classified before any chart was drawn, as AGENTS.md step 1 asks.

| Column | Role | Notes |
|---|---|---|
| Row ID | ID / name | Per-row counter, unique. Not a business key; never used for grouping. |
| Order ID | ID / name | 5,009 orders. Used to count orders and to group line items of one order. |
| Order Date | date | Date of the order, stored as text MM/DD/YYYY. Used for trend and seasonality. |
| Ship Date | date | Date the order shipped, stored as text MM/DD/YYYY. Used for days-to-ship. |
| Ship Mode | category | 4 values (First Class, Same Day, Second Class, Standard Class). |
| Customer ID | ID / name | 793 customers. Identifier, never used as a category. |
| Customer Name | ID / name | 793 names, 1:1 with Customer ID. Identifier. |
| Segment | category | 3 values (Consumer, Corporate, Home Office). |
| Country | category | 1 value (United States). Constant, so it carries no information. |
| City | category | 531 values: above the 15-level limit, so only the top 10 are shown. |
| State | category | 49 values: above the 15-level limit, so only the top 10 are shown. |
| Postal Code | ID / name | 631 values. A label, not a quantity; kept as text and used in no calculation. |
| Region | category | 4 values (Central, East, South, West). |
| Product ID | ID / name | 1,862 products. Identifier. |
| Category | category | 3 values (Furniture, Office Supplies, Technology). |
| Sub-Category | category | 17 values: above the 15-level limit, so only the top 10 are shown. |
| Product Name | ID / name | 1,850 names. Identifier; not used as a category. |
| Sales | numeric measure | Amount per line. The file states no currency or unit, so none is assumed. |
| Quantity | numeric measure | Units per line, whole numbers 1-14. |
| Discount | numeric measure | Fraction of price discounted, 0 to 0.8 (a rate, not an amount). |
| Profit | numeric measure | Amount per line, can be negative. No currency stated in the file. |

Rules applied from this table:

- ID / name columns are never used as categories.
- Categories with more than 15 unique values (City, State, Sub-Category) are shown as the top 10 only.
- Profit margin is computed only because both Sales and Profit exist in the file.
- The file states no currency or unit for Sales, Discount or Profit, so charts and text show the values as given and name no currency.
