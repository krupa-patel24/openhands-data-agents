# Rules for Weekly Report Agent

- Input is data/latest.csv. Never modify it.
- Reuse the cleaning and EDA rules from ../1-auto-eda/AGENTS.md.
- Calculate KPIs: total rows, total revenue, average order value, top 3 categories.
- Compare with outputs/previous_kpis.json and report % change. If that file does not exist, create it and say "first run".
- Write outputs/weekly_report_<YYYY-MM-DD>.md, then update previous_kpis.json.
- If any step fails, write the error to outputs/error_log.md and stop.
