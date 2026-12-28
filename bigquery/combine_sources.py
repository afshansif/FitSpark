# PART CODE: <write the code your instructor gave you for Part 3>
"""Step 1.6 option B and steps 3.5 to 3.7.

    python bigquery/combine_sources.py make                 write two 500-row CSV files to upload to Google Sheets
    python bigquery/combine_sources.py combine [link link]  combine, clean and explode (default: the two local files)
    ... combine --project <project id>                      also load the results to the BigQuery dataset "survey"
"""
import argparse
import os

import pandas as pd

from fitspark import cleaning, config

FILES = [config.DATA / "sheet_2023.csv", config.DATA / "sheet_2024.csv"]


def make():
    """The second sheet deliberately uses other column names, lacks a column and has untidy city names."""
    df = cleaning.clean_pandas(pd.read_csv(config.SESSIONS_CSV, parse_dates=["sim_session_ts"]))
    cols = {"sim_session_id": "Session ID", "sim_session_ts": "Date", "sim_city": "City", "workout_type": "Workout Type",
            "calories_burned": "Calories Burned", "target_muscle_group": "Muscles", "sim_booking_channel": "Channel"}
    for path, year in zip(FILES, (2023, 2024)):
        part = df[df.sim_session_ts.dt.year == year].sample(500, random_state=config.SEED)[list(cols)].rename(columns=cols)
        if year == 2024:
            part = part.drop(columns="Channel").rename(columns={"City": "city ", "Calories Burned": "calories_burned"})
            part["city "] = part["city "].where(part.index % 5 != 0, " " + part["city "].str.upper())
        part.to_csv(path, index=False)
        print(path, len(part), "rows")


def combine(frames: list) -> pd.DataFrame:
    tidy = [f.rename(columns=lambda c: c.strip().lower().replace(" ", "_")).assign(source=i) for i, f in enumerate(frames, 1)]
    return pd.concat(tidy, ignore_index=True)  # a column missing from one sheet becomes empty


def clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.drop_duplicates("session_id").drop(columns="session_id").copy()
    df["channel"] = df.channel.fillna("Unknown")
    df["city"] = df.city.str.strip().str.title()
    df["date"] = pd.to_datetime(df.date)
    df["calories_burned"] = pd.to_numeric(df.calories_burned, errors="coerce")
    df["calories_burned"] = df.calories_burned.fillna(df.calories_burned.median())
    return df


def explode(df: pd.DataFrame) -> pd.DataFrame:
    """One row for each muscle: 'Back, Core' becomes two rows."""
    out = df.assign(muscle=df.muscles.str.split(",")).explode("muscle")
    out["muscle"] = out.muscle.str.strip().str.title()
    return out.drop(columns="muscles").reset_index(drop=True)


def load(project, cleaned, exploded):
    import pandas_gbq
    from google.cloud import bigquery
    from google.oauth2 import service_account
    creds = service_account.Credentials.from_service_account_file(os.environ["GOOGLE_APPLICATION_CREDENTIALS"])
    client = bigquery.Client(project=project, credentials=creds, location="US")
    client.create_dataset("survey", exists_ok=True)
    job = client.load_table_from_dataframe(cleaned, f"{project}.survey.responses",
                                           job_config=bigquery.LoadJobConfig(write_disposition="WRITE_TRUNCATE"))
    job.result()
    print("official client: job", job.job_id)
    pandas_gbq.to_gbq(exploded, "survey.responses_by_muscle", project_id=project, credentials=creds,
                      if_exists="replace", location="US")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["make", "combine"])
    ap.add_argument("links", nargs="*")
    ap.add_argument("--project")
    args = ap.parse_args()
    if args.action == "make":
        return make()
    frames = [pd.read_csv(x) for x in (args.links or FILES)]
    both = combine(frames)
    cleaned = clean(both)
    exploded = explode(cleaned)
    print("sheets", [len(f) for f in frames], "| combined", len(both), "| cleaned", len(cleaned), "| exploded", len(exploded))
    if args.project:
        load(args.project, cleaned, exploded)


if __name__ == "__main__":
    main()
