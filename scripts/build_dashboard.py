# PART CODE: <write the code your instructor gave you for Part 7>
"""Builds data/dashboard.html, an interactive dashboard that opens in any browser. No Power BI or server needed.

    python scripts/build_dashboard.py             data/dashboard.html, every filter
    python scripts/build_dashboard.py --public    site/index.html for the web: totals only, no session rows

It uses the same figures as powerbi/measures.dax. Money, dates, cities, channels and plans are simulated.
"""
import json
import sys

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
    rows = pd.concat([*cols, pd.Series(1, index=s.index)], axis=1).to_numpy().tolist()
    return {"lists": lists, "places": places, "filters": ["year", "city", "type", "channel", "plan"],
            "time": rows, "mix": rows, "exercise": rows}


def totals(p: dict) -> dict:
    """The same data added up into three small tables. -1 marks a category that a table does not split by."""
    names = ["month", "city", "type", "channel", "plan", "exercise", "units", "revenue", "expense", "sessions"]
    df = pd.DataFrame(p["time"], columns=names)
    first = {m[:4]: i for i, m in reversed(list(enumerate(p["lists"]["month"])))}
    year = df.month.map(lambda i: first[p["lists"]["month"][i][:4]])  # a year is stored as its first month

    def add_up(d, keep):
        d = d.assign(**{c: -1 for c in names[:6] if c not in keep})
        return d.groupby(names[:6], as_index=False).sum()[names].to_numpy().tolist()

    return {**p, "filters": ["year", "city", "type"], "time": add_up(df, ["month", "city", "type"]),
            "mix": add_up(df.assign(month=year), ["month", "type", "city", "channel", "plan"]),
            "exercise": add_up(df.assign(month=year), ["month", "type", "exercise"])}


def main():
    s = cleaning.clean_pandas(pd.read_csv(config.SESSIONS_CSV))
    public = "--public" in sys.argv[1:]
    p = payload(s)
    data = json.dumps(totals(p) if public else p, separators=(",", ":")).replace("<", "\\u003c")
    out = config.ROOT / "site" / "index.html" if public else config.DATA / "dashboard.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(TEMPLATE.read_text().replace("/*DATA*/null", data))
    print(f"{out}: {out.stat().st_size / 1e6:.1f} MB, {len(s):,} sessions, revenue {s.sim_revenue.sum():,.0f} PKR, "
          f"profit {s.sim_profit.sum():,.0f} PKR")


if __name__ == "__main__":
    main()
