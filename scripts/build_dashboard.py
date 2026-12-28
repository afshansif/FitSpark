# PART CODE: <write the code your instructor gave you for Part 7>
"""Builds data/dashboard.html, an interactive dashboard that opens in any browser. No Power BI or server needed.

    python scripts/build_dashboard.py

It uses the same figures as powerbi/measures.dax. Money, dates, cities, channels and plans are simulated.
"""
import json

import pandas as pd

from fitspark import cleaning, config

TEMPLATE = config.ROOT / "scripts" / "dashboard_template.html"


def payload(s: pd.DataFrame) -> dict:
    """The sessions as small number rows: category values are replaced by their position in a list."""
    month = pd.to_datetime(s.sim_session_ts).dt.strftime("%Y-%m")
    lists, cols = {}, []
    for name, col in {"month": month, "city": s.sim_city, "type": s.workout_type, "channel": s.sim_booking_channel,
                      "plan": s.sim_plan_id, "exercise": s.name_of_exercise}.items():
        lists[name] = sorted(col.unique())
        cols.append(col.map({v: i for i, v in enumerate(lists[name])}))
    plans = pd.read_csv(config.PLANS_CSV).set_index("sim_plan_id").sim_plan_name
    lists["plan"] = [plans[p] for p in lists["plan"]]
    cols += [s.sim_quantity, s.sim_revenue.round(0).astype(int), s.sim_expense.round(0).astype(int)]
    b = pd.read_csv(config.BRANCHES_CSV).drop_duplicates("sim_city").set_index("sim_city")
    places = [[float(b.sim_latitude[c]), float(b.sim_longitude[c])] for c in lists["city"]]
    return {"lists": lists, "places": places, "rows": pd.concat(cols, axis=1).to_numpy().tolist()}


def main():
    s = cleaning.clean_pandas(pd.read_csv(config.SESSIONS_CSV))
    data = json.dumps(payload(s), separators=(",", ":")).replace("<", "\\u003c")
    out = config.DATA / "dashboard.html"
    out.write_text(TEMPLATE.read_text().replace("/*DATA*/null", data))
    print(f"{out}: {out.stat().st_size / 1e6:.1f} MB, {len(s):,} sessions, revenue {s.sim_revenue.sum():,.0f} PKR, "
          f"profit {s.sim_profit.sum():,.0f} PKR")


if __name__ == "__main__":
    main()
