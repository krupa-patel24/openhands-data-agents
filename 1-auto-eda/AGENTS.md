# Rules for Auto EDA Agent

- Use Python with pandas, matplotlib, seaborn only.
- Never modify files inside data/. Save cleaned data as outputs/cleaned.csv.
- Save every chart as PNG in outputs/charts/ with a descriptive filename.
- Every chart must have a title, axis labels, and readable fonts.
- Write the final report to outputs/report.md in simple business language.
- If a column has more than 40% missing values, do not impute it. Report it instead.
- Only use the data in the file. Do not make up numbers.
- If something fails, explain the error in outputs/report.md under "Issues" and continue with the rest.
