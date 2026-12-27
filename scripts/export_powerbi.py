"""Writes the files Power BI needs (CSV, Excel, JSON and a MySQL script) to data/powerbi."""
import pandas as pd

from fitspark import cleaning, config

COLUMNS = ["sim_session_id", "sim_session_ts", "sim_branch_id", "sim_plan_id", "sim_booking_channel", "sim_quantity",
           "sim_unit_price", "sim_unit_cost", "workout_type", "name_of_exercise", "gender", "age", "experience_level",
           "session_duration_hours", "calories_burned", "diet_type", "rating"]


def main():
    out = config.DATA / "powerbi"
    out.mkdir(parents=True, exist_ok=True)
    s = cleaning.clean_pandas(pd.read_csv(config.SESSIONS_CSV))[COLUMNS]
    s.to_csv(out / "sessions.csv", index=False)
    pd.read_csv(config.BRANCHES_CSV).to_excel(out / "branches.xlsx", index=False)
    plans = pd.read_csv(config.PLANS_CSV)
    plans.to_json(out / "plans.json", orient="records", indent=2)
    ex = s.groupby("name_of_exercise").agg(sessions=("sim_session_id", "count"), avg_kcal=("calories_burned", "mean")).round(2).reset_index()
    values = ",\n".join("('{}', {}, {})".format(r.name_of_exercise.replace("'", "''"), r.sessions, r.avg_kcal) for r in ex.itertuples())
    (out / "exercises_mysql.sql").write_text(
        "CREATE DATABASE IF NOT EXISTS fitspark;\nUSE fitspark;\nDROP TABLE IF EXISTS exercises;\n"
        "CREATE TABLE exercises (name_of_exercise VARCHAR(80) PRIMARY KEY, sessions INT, avg_kcal DECIMAL(8,2));\n"
        f"INSERT INTO exercises VALUES\n{values};\n")
    for f in sorted(out.iterdir()):
        print(f"{f.name}: {f.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
