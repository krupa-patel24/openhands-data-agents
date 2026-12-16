# Rules for Auto EDA Agent (works for ANY CSV dataset)

## General
- Use Python with pandas, matplotlib, seaborn only.
- Never modify files inside data/. Save cleaned data as outputs/cleaned.csv.
- Only use the data in the file. Do not make up numbers or add general business claims.
- Do not assume currency or units. State them only if the file says so.
- If something fails, explain it in report.md under "Issues" and continue.

## Step 1: Understand the columns first
- Before any chart, classify every column as: date, numeric measure, category, or ID/name.
- Save this table as outputs/column_roles.md.
- Never use ID columns as categories. For categories with more than 15 unique values, show only the top 10.
- Only compute a metric (like profit margin) if the needed columns exist. Otherwise skip it and say so.

## Step 2: Cleaning
- Read with the right encoding (try utf-8, then cp1252).
- Fix data types, trim spaces, treat missing values per the 40% rule: if a column has more than 40% missing, report it, do not impute it.
- If rows are removed (exact duplicates), list their IDs as an ASSUMPTION and show raw totals next to cleaned totals.
- Read ID-like columns (Postal Code, ZIP, phone, any ID) as text (dtype=str) from the start. Count digits by text length, never by numeric value.
- If a US postal column has 4-digit values only in states whose zips start with 0, treat it as a lost leading zero. Say so as an ASSUMPTION, and pad to 5 digits only in a separate column.

## Step 3: Chart plan, then charts
- First write outputs/chart_plan.md: for each chart, the columns used and why that chart type fits.
- Choose by column type: histogram for one numeric (log scale if all values are positive and skew is above 3); line chart for numeric over time (by month, or by year if under 24 months of data); horizontal sorted bar for a numeric by category; scatter for two numerics; correlation heatmap only with 4 or more numeric columns.
- Make 5 to 7 charts, each with ONE clear message.
- Every chart needs: a title that says what it shows, axis labels with units (only if known), readable fonts, bar charts starting at zero, bars sorted by value, no 3D, no pie charts with more than 5 slices.
- If two series have very different scales (like sales and profit), use separate panels.
- For rates or averages by group, show the number of rows (n) per group.
- Colour must match the title. If only two colours are used, do not call it "coloured by value".
- Hide the duplicate half of a correlation heatmap.
- Save charts as PNG in outputs/charts/.

## Step 4: Report (outputs/report.md)
- Start with a 5-line summary of the key findings.
- Embed every chart with Markdown image links, like ![Title](charts/01_name.png).
- Then: dataset summary, cleaning steps, top 5 insights, 3 recommended next steps from the data only.
- If there is a date column, check change per period and any seasonality (by calendar month) before using words like "steady" or "growing".
- Say "is associated with", not "causes", unless the data proves it.
- Use the real script file name.

## Step 5: Self-check before finishing
- Recompute 5 numbers shown in the report (row count, one total, one group value, one percentage, one chart value) directly from the CSV and write "Verification: passed/failed" in report.md.
