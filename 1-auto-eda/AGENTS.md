# Rules for Auto EDA Agent

- Use Python with pandas, matplotlib, seaborn only.
- Never modify files inside data/. Save cleaned data as outputs/cleaned.csv.
- Save every chart as PNG in outputs/charts/ with a descriptive filename.
- Every chart must have a title, axis labels, and readable fonts.
- Write the final report to outputs/report.md in simple business language.
- If a column has more than 40% missing values, do not impute it. Report it instead.
- Only use the data in the file. Do not make up numbers.
- If something fails, explain the error in outputs/report.md under "Issues" and continue with the rest.

- - Start report.md with a 5-line summary: the top findings and the main numbers.
- Embed every chart in the report with Markdown image links, like ![Chart title](charts/01_name.png).
- Use the real script file name in the report.
- If rows are removed, show the raw totals next to the cleaned totals, and list the removed Row IDs as an assumption.
- Check year-over-year change before using words like "steady" or "consistent".
- Say "is associated with", not "causes", unless the data proves it.
- Recommendations must come only from the data. No general business claims.
- Do not state the currency unless the file says it.
