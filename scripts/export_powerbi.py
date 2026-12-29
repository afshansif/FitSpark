"""Writes the files Power BI needs to data/powerbi.

Four separate sources (CSV, Excel, JSON, MySQL script) are for Power BI Desktop. fitspark_powerbi.xlsx holds
the same tables in one workbook, for Power BI in the browser.
"""
import pandas as pd
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

from fitspark import cleaning, config

COLUMNS = ["sim_session_id", "sim_session_ts", "sim_branch_id", "sim_plan_id", "sim_booking_channel", "sim_quantity",
           "sim_unit_price", "sim_unit_cost", "workout_type", "name_of_exercise", "gender", "age", "experience_level",
           "session_duration_hours", "calories_burned", "diet_type", "rating"]


def write_workbook(path, tables):
    """One sheet per table, each marked as an Excel table so Power BI picks it up by name."""
    with pd.ExcelWriter(path, engine="openpyxl", datetime_format="yyyy-mm-dd") as xl:
        for name, df in tables.items():
            df.to_excel(xl, sheet_name=name, index=False)
            t = Table(displayName=name, ref=f"A1:{get_column_letter(df.shape[1])}{len(df) + 1}")
            t.tableStyleInfo = TableStyleInfo(name="TableStyleLight1")
            xl.sheets[name].add_table(t)


def online_tables(s, branches, plans, ex):
    s = s.copy()
    ts = pd.to_datetime(s.pop("sim_session_ts"))
    s.insert(1, "session_date", ts.dt.normalize())
    s["revenue"] = s.sim_quantity * s.sim_unit_price
    s["expenses"] = s.sim_quantity * s.sim_unit_cost
    s["profit"] = s.revenue - s.expenses
    # Same limits as the Intensity column in measures.dax
    s["intensity"] = pd.cut(s.calories_burned, [-1, 911, 1553, float("inf")], right=False,
                            labels=["Light", "Moderate", "Intense"]).astype(object)
    days = pd.DataFrame({"date": pd.date_range("2023-01-01", "2025-12-31")})
    days["year"] = days.date.dt.year.astype(str)
    days["month"] = days.date.dt.strftime("%Y-%m")
    return {"Sessions": s, "Branches": branches, "Plans": plans, "Exercises": ex, "Calendar": days}


def main():
    out = config.DATA / "powerbi"
    out.mkdir(parents=True, exist_ok=True)
    s = cleaning.clean_pandas(pd.read_csv(config.SESSIONS_CSV))[COLUMNS]
    s.to_csv(out / "sessions.csv", index=False)
    branches = pd.read_csv(config.BRANCHES_CSV)
    branches.to_excel(out / "branches.xlsx", index=False)
    plans = pd.read_csv(config.PLANS_CSV)
    plans.to_json(out / "plans.json", orient="records", indent=2)
    ex = s.groupby("name_of_exercise").agg(sessions=("sim_session_id", "count"), avg_kcal=("calories_burned", "mean")).round(2).reset_index()
    values = ",\n".join("('{}', {}, {})".format(r.name_of_exercise.replace("'", "''"), r.sessions, r.avg_kcal) for r in ex.itertuples())
    (out / "exercises_mysql.sql").write_text(
        "CREATE DATABASE IF NOT EXISTS fitspark;\nUSE fitspark;\nDROP TABLE IF EXISTS exercises;\n"
        "CREATE TABLE exercises (name_of_exercise VARCHAR(80) PRIMARY KEY, sessions INT, avg_kcal DECIMAL(8,2));\n"
        f"INSERT INTO exercises VALUES\n{values};\n")
    write_workbook(out / "fitspark_powerbi.xlsx", online_tables(s, branches, plans, ex))
    for f in sorted(out.iterdir()):
        print(f"{f.name}: {f.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
