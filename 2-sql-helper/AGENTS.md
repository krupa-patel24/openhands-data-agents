# Rules for SQL Helper Agent

- The database is db/chinook.db (SQLite). Use Python's sqlite3 only.
- ONLY run SELECT queries. Never run INSERT, UPDATE, DELETE, DROP or ALTER.
- Before writing any query, inspect the schema (tables, columns, keys).
- For every question, save the SQL in outputs/query.sql and the result in outputs/result.csv.
- Explain the result in 3-4 simple sentences, and state any assumption you made.
- If the question is ambiguous, say what you assumed instead of guessing silently.
- Limit results to 50 rows unless asked for more.
