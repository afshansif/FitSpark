"""Data quality rules (steps 6.1 and 6.2). Each rule is a condition that marks a BAD row."""
from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F

VALID_TYPES = ["Strength", "Yoga", "HIIT", "Cardio"]
VALID_CHANNELS = ["App", "Website", "Walk-in", "Phone"]
OLDEST = "2023-01-01"
NEWEST = "2025-12-31 23:59:59"


def rules(branch_ids: list) -> dict:
    """rule name -> (kind, condition that is true for a bad row)."""
    c = F.col
    return {
        "missing_review": ("missing", c("sim_review").isNull()),
        "missing_unit_cost": ("missing", c("sim_unit_cost").isNull()),
        "missing_channel": ("missing", c("sim_booking_channel").isNull()),
        "duplicate_session_id": ("duplicate",
                                 F.row_number().over(Window.partitionBy("sim_session_id").orderBy("sim_session_ts")) > 1),
        "invalid_age": ("invalid", ~c("age").between(16, 100)),
        "invalid_workout_type": ("invalid", ~c("workout_type").isin(VALID_TYPES)),
        "invalid_quantity": ("invalid", c("sim_quantity") <= 0),
        "negative_sugar": ("invalid", c("sugar_g") < 0),
        "unknown_branch": ("inconsistent", ~c("sim_branch_id").isin(branch_ids)),
        "avg_bpm_above_max": ("inconsistent", c("avg_bpm") > c("max_bpm")),
        "bmi_mismatch": ("inconsistent",
                         F.abs(c("bmi") - c("weight_kg") / F.pow(c("height_m"), 2)) > 0.5),
        "cost_above_price": ("inconsistent", c("sim_unit_cost") > c("sim_unit_price")),
        "out_of_date": ("out of date", c("sim_session_ts") < F.lit(OLDEST).cast("timestamp")),
        "future_date": ("out of date", c("sim_session_ts") > F.lit(NEWEST).cast("timestamp")),
    }


def flag(df: DataFrame, branch_ids: list) -> DataFrame:
    """Adds one bad_<rule> column (0 or 1) for each rule. A null condition counts as not violated."""
    for name, (_, bad) in rules(branch_ids).items():
        df = df.withColumn(f"bad_{name}", F.coalesce(bad.cast("int"), F.lit(0)))
    return df


def report(df: DataFrame, branch_ids: list) -> list:
    """[(rule, kind, number of bad rows)]"""
    rs = rules(branch_ids)
    row = flag(df, branch_ids).agg(*[F.sum(f"bad_{r}").alias(r) for r in rs]).first()
    return [(r, rs[r][0], row[r]) for r in rs]
