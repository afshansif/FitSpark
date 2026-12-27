"""Adds the columns the brief requires and the public dataset does not have.

Every generated column starts with ``sim_``. None of them is real, and none is used
as a feature by the machine learning models. Generation is repeatable (seed 7).
"""
import re

import numpy as np
import pandas as pd

from .config import BRANCHES_CSV, DATA, PLANS_CSV, RAW_CSV, SEED, SESSIONS_CSV

START, END = pd.Timestamp("2023-01-01"), pd.Timestamp("2025-12-31")
N_DUPLICATES = 200
ORPHAN_BRANCH = "BR99"  # used on a few sessions and absent from the lookup table
MISSING = {"sim_review": 0.03, "sim_unit_cost": 0.02, "sim_booking_channel": 0.015}

# City coordinates are real and approximate; the branches themselves are invented.
BRANCHES = pd.DataFrame(
    [
        ("BR01", "FitSpark Peshawar", "Peshawar", "Khyber Pakhtunkhwa", 34.01, 71.58, 120),
        ("BR02", "FitSpark Islamabad", "Islamabad", "Islamabad Capital Territory", 33.69, 73.05, 150),
        ("BR03", "FitSpark Lahore", "Lahore", "Punjab", 31.55, 74.34, 200),
        ("BR04", "FitSpark Karachi", "Karachi", "Sindh", 24.86, 67.01, 220),
        ("BR05", "FitSpark Quetta", "Quetta", "Balochistan", 30.18, 66.98, 80),
        ("BR06", "FitSpark Multan", "Multan", "Punjab", 30.16, 71.52, 90),
        ("BR07", "FitSpark Faisalabad", "Faisalabad", "Punjab", 31.42, 73.09, 110),
        # No sessions: gives the outer joins an unmatched branch to find.
        ("BR08", "FitSpark Abbottabad", "Abbottabad", "Khyber Pakhtunkhwa", 34.17, 73.22, 60),
    ],
    columns=["sim_branch_id", "sim_branch_name", "sim_city", "sim_province",
             "sim_latitude", "sim_longitude", "sim_capacity"],
)
BRANCH_WEIGHTS = [0.17, 0.16, 0.22, 0.21, 0.06, 0.08, 0.10]

PLANS = pd.DataFrame(
    [("PL1", "Basic", 0.00), ("PL2", "Standard", 0.10), ("PL3", "Premium", 0.20)],
    columns=["sim_plan_id", "sim_plan_name", "sim_plan_discount"],
)

BASE_PRICE = {"Yoga": 900, "Cardio": 700, "Strength": 1000, "HIIT": 1200}  # PKR per booking

REVIEWS = {
    "low": ["Terrible session, the {eq} was broken", "Very disappointing, too crowded and noisy",
            "Bad experience, the trainer was late again", "I hated the {wt} class, poor instructions"],
    "mid": ["The {wt} class was okay, nothing special", "Average session, the {eq} was available",
            "It was a normal {wt} workout", "Session went as scheduled"],
    "high": ["Excellent {wt} session, I loved it", "Great trainer and very clean {eq}",
             "Amazing workout, best gym in {city}", "Really good {wt} class, happy with my progress"],
}


def snake(name: str) -> str:
    """'Session_Duration (hours)' -> 'session_duration_hours'."""
    return re.sub(r"_+", "_", re.sub(r"[^0-9a-zA-Z]+", "_", name)).strip("_").lower()


def _review(rng, rating, wt, eq, city):
    bucket = "low" if rating < 2.5 else "mid" if rating < 3.5 else "high"
    text = rng.choice(REVIEWS[bucket]).format(wt=wt, eq=eq.lower(), city=city)
    # Mess the text up on purpose, so that there is something to clean.
    style = rng.random()
    if style < 0.15:
        text = f"  {text.upper()}!!!  "
    elif style < 0.30:
        text = text.replace(" ", "   ") + " ???"
    elif style < 0.40:
        text = f"<p>{text}</p> #gym"
    return text


def enrich(raw: pd.DataFrame, seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    df = raw.rename(columns=snake)
    n = len(df)

    # More sessions in later years and a January peak.
    days = pd.date_range(START, END)
    weight = 1 + 0.25 * (days.year.to_numpy() - START.year) + np.where(days.month == 1, 0.5, 0)
    date = pd.to_datetime(rng.choice(days, n, p=weight / weight.sum()))
    minute = rng.integers(6 * 60, 22 * 60, n)

    branch = rng.choice(BRANCHES.sim_branch_id[:7], n, p=BRANCH_WEIGHTS)
    city = pd.Series(branch).map(BRANCHES.set_index("sim_branch_id").sim_city).to_numpy()
    plan = rng.choice(PLANS.sim_plan_id, n, p=[0.5, 0.3, 0.2])
    discount = pd.Series(plan).map(PLANS.set_index("sim_plan_id").sim_plan_discount).to_numpy()
    price = (df.workout_type.map(BASE_PRICE).to_numpy() * (1 - discount)
             * 1.12 ** (date.year.to_numpy() - START.year) * rng.normal(1, 0.04, n)).round(0)

    new = pd.DataFrame({
        "sim_session_id": [f"S{i:06d}" for i in range(1, n + 1)],
        "sim_session_ts": date + pd.to_timedelta(minute, unit="min"),
        "sim_branch_id": branch,
        "sim_city": city,
        "sim_plan_id": plan,
        "sim_booking_channel": rng.choice(["App", "Website", "Walk-in", "Phone"], n, p=[.45, .25, .2, .1]),
        "sim_quantity": rng.integers(1, 6, n),
        "sim_unit_price": price,
        "sim_unit_cost": (price * rng.uniform(0.55, 0.85, n)).round(0),
        "sim_review": [_review(rng, *row) for row in
                       zip(df.rating, df.workout_type, df.equipment_needed, city)],
    }, index=df.index)
    df = pd.concat([new, df], axis=1)

    df.loc[rng.choice(n, 40, replace=False), "sim_branch_id"] = ORPHAN_BRANCH
    for col, share in MISSING.items():
        df.loc[rng.choice(n, int(n * share), replace=False), col] = np.nan

    dup = df.sample(N_DUPLICATES, random_state=seed)
    df["sim_is_added_duplicate"] = 0
    df = pd.concat([df, dup.assign(sim_is_added_duplicate=1)], ignore_index=True)
    return df


def main():
    DATA.mkdir(exist_ok=True)
    df = enrich(pd.read_csv(RAW_CSV))
    df.to_csv(SESSIONS_CSV, index=False)
    BRANCHES.to_csv(BRANCHES_CSV, index=False)
    PLANS.to_csv(PLANS_CSV, index=False)
    print(f"{SESSIONS_CSV.name}: {len(df):,} rows, {df.shape[1]} columns "
          f"({sum(c.startswith('sim_') for c in df)} simulated)")


if __name__ == "__main__":
    main()
