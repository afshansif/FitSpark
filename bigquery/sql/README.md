# BigQuery SQL

Run a file with `python bigquery/run_sql.py <file> --project <id>`; it prints each result and its job ID.

- `taxi.sql`: ten queries on the 2018 New York taxi data, covering the themes of steps 3.8 to 3.10. They are the
  project's own. The brief asks for queries 1 to 10 of the instructor's lab manual, which is not available here.
- `own_data.sql`: questions about the project's own tables (step 3.10).

Both files were tested on local copies of the data in DuckDB (taxi: January 2018, 8.76 million trips; own data: the
600-session sample). They have not been run in BigQuery itself.
