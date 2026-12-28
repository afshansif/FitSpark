# PART CODE: <write the code your instructor gave you for Part 3>
"""Steps 3.8 to 3.10: run every query of a .sql file in BigQuery and show its job ID.

    python bigquery/run_sql.py bigquery/sql/taxi.sql --project <id> --month 2018-01
    python bigquery/run_sql.py bigquery/sql/own_data.sql --project <id>
    ... --estimate      only show how much data each query would read; nothing is run

Credentials: set GOOGLE_APPLICATION_CREDENTIALS to the service account file. Keep it outside this repository.
A query that would read more than --max-gb is refused, which protects the free monthly allowance.
"""
import argparse
import datetime as dt
import os
import re
from pathlib import Path


def queries(sql: str, project: str, month: str) -> list:
    """(title, query) pairs. Each query starts with a comment line such as '-- 1. Title' or '-- A. Title'."""
    start = dt.datetime.strptime(month, "%Y-%m").date().isoformat()
    if not re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]", project):
        raise ValueError(f"not a project ID: {project}")
    sql = sql.replace("PROJECT_ID", project).replace("MONTH_START", start)
    parts = re.split(r"^-- ((?:\d+|[A-Z])\. .*)$", sql, flags=re.M)
    return [(title, body.strip().rstrip(";")) for title, body in zip(parts[1::2], parts[2::2])]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", type=Path)
    ap.add_argument("--project", required=True)
    ap.add_argument("--month", default="2018-01", help="the month your instructor assigns")
    ap.add_argument("--estimate", action="store_true")
    ap.add_argument("--max-gb", type=float, default=10)
    args = ap.parse_args()
    todo = queries(args.file.read_text(), args.project, args.month)

    from google.cloud import bigquery
    from google.oauth2 import service_account
    creds = service_account.Credentials.from_service_account_file(os.environ["GOOGLE_APPLICATION_CREDENTIALS"])
    client = bigquery.Client(project=args.project, credentials=creds, location="US")
    for title, query in todo:
        config = bigquery.QueryJobConfig(dry_run=args.estimate, use_query_cache=not args.estimate)
        if not args.estimate:
            config.maximum_bytes_billed = int(args.max_gb * 1e9)
        job = client.query(query, job_config=config)
        print(f"\n== {title}")
        if not args.estimate:
            table = job.to_dataframe(create_bqstorage_client=False)
            for f in job.result().schema:  # BigQuery's exact decimals print badly
                if f.field_type == "NUMERIC":
                    table[f.name] = table[f.name].astype(float)
            print(table.to_string(index=False, max_rows=40))
            print("job ID:", job.job_id)
        print(f"data read: {job.total_bytes_processed / 1e9:.2f} GB")


if __name__ == "__main__":
    main()
