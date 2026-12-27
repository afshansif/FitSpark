# PART CODE: <write the code your instructor gave you for Part 3>
"""Steps 3.3 and 3.4: normalise at least 500 sessions, load them to BigQuery and read them back.

    python bigquery/etl.py --dry-run             build the tables and print their sizes; no cloud needed
    python bigquery/etl.py --project <project id>
    python bigquery/etl.py --project <id> --sheet <published CSV link>

Credentials: set GOOGLE_APPLICATION_CREDENTIALS to the service account file. Keep it outside this repository.
Every load replaces the whole table, so running it twice cannot create duplicates.
"""
import argparse
import os

import pandas as pd

from fitspark import cleaning, config

SESSION_COLUMNS = ["sim_session_id", "sim_session_ts", "sim_branch_id", "sim_plan_id", "sim_booking_channel",
                   "workout_type", "session_duration_hours", "calories_burned", "sim_quantity",
                   "sim_unit_price", "sim_unit_cost"]


def normalise(rows: pd.DataFrame, now=None) -> dict:
    """One transaction table and two lookup tables. The last version of a repeated session wins."""
    now = now or pd.Timestamp.now(tz="UTC")
    fact = rows[SESSION_COLUMNS].drop_duplicates("sim_session_id", keep="last").reset_index(drop=True)
    fact["sim_session_ts"] = pd.to_datetime(fact.sim_session_ts)
    tables = {
        "sessions": fact,
        "branches": pd.read_csv(config.BRANCHES_CSV).drop_duplicates("sim_branch_id"),
        "plans": pd.read_csv(config.PLANS_CSV).drop_duplicates("sim_plan_id"),
    }
    return {name: t.assign(load_data=now) for name, t in tables.items()}


def sample_rows(n: int = 600) -> pd.DataFrame:
    return cleaning.clean_pandas(pd.read_csv(config.SESSIONS_CSV)).sample(n, random_state=config.SEED)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project")
    ap.add_argument("--dataset", default="sales_dw")
    ap.add_argument("--sheet", help="CSV link of the Google Sheet; the default is a sample of the local data")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    tables = normalise(pd.read_csv(args.sheet) if args.sheet else sample_rows())
    for name, t in tables.items():
        print(f"{name}: {len(t)} rows, {t.shape[1]} columns")
    if args.dry_run:
        return
    if not args.project:
        ap.error("--project is required")

    import pandas_gbq
    from google.cloud import bigquery
    from google.oauth2 import service_account
    creds = service_account.Credentials.from_service_account_file(os.environ["GOOGLE_APPLICATION_CREDENTIALS"])
    client = bigquery.Client(project=args.project, credentials=creds, location="US")
    for name, t in tables.items():
        pandas_gbq.to_gbq(t, f"{args.dataset}.{name}", project_id=args.project, credentials=creds,
                          if_exists="replace", location="US")
    full = f"{args.project}.{args.dataset}.sessions"
    job = client.query(f"SELECT COUNT(*) AS n FROM `{full}`")
    print("client.query     ", next(iter(job.result())).n, "| job", job.job_id)
    print("client.list_rows ", client.list_rows(full).total_rows)
    print("read_gbq         ", len(pandas_gbq.read_gbq(f"SELECT * FROM `{full}`", project_id=args.project,
                                                       credentials=creds, location="US")))


if __name__ == "__main__":
    main()
