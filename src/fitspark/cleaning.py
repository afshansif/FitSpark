"""The cleaning rules, written once in PySpark and once in pandas.

Both versions must give the same result; tests/test_cleaning.py checks that.
"""
import pandas as pd
from pyspark.sql import DataFrame
from pyspark.sql import functions as F

# The source added small random noise to whole numbers (for example level 2.01).
ROUND_TO_INT = ["workout_frequency_days_week", "experience_level", "daily_meals_frequency", "sets"]
# The same noise pushed some values that cannot be negative below zero.
NOT_NEGATIVE = ["sugar_g", "cholesterol_mg", "physical_exercise"]
# Constant, or unusable (values around 1e19).
DROP = ["meal_name", "burns_calories_per_30_min_bc", "sim_is_added_duplicate"]


def clean_text(col):
    """Lower case, no HTML tags, letters only, single spaces."""
    col = F.regexp_replace(F.lower(col), r"<[^>]+>|#\w+", " ")
    col = F.regexp_replace(col, r"[^a-z\s-]", " ")
    return F.trim(F.regexp_replace(col, r"\s+", " "))


def clean_spark(df: DataFrame) -> DataFrame:
    df = df.filter(F.col("sim_is_added_duplicate") == 0).dropDuplicates(["sim_session_id"])
    for c in ROUND_TO_INT:
        df = df.withColumn(c, F.floor(F.col(c) + 0.5).cast("int"))
    for c in NOT_NEGATIVE:
        df = df.withColumn(c, F.greatest(F.col(c), F.lit(0.0)))
    cost_ratio = df.select((F.sum("sim_unit_cost") / F.sum(
        F.when(F.col("sim_unit_cost").isNotNull(), F.col("sim_unit_price")))).alias("r")).first()["r"]
    return (
        df.withColumn("sim_unit_cost", F.coalesce("sim_unit_cost", F.col("sim_unit_price") * cost_ratio))
        .fillna({"sim_booking_channel": "Unknown", "sim_review": ""})
        .withColumn("sim_review_clean", clean_text(F.col("sim_review")))
        .withColumn("sim_revenue", F.col("sim_quantity") * F.col("sim_unit_price"))
        .withColumn("sim_expense", F.col("sim_quantity") * F.col("sim_unit_cost"))
        .withColumn("sim_profit", F.col("sim_revenue") - F.col("sim_expense"))
        .drop(*DROP)
    )


def clean_pandas(df: pd.DataFrame) -> pd.DataFrame:
    df = df[df.sim_is_added_duplicate == 0].drop_duplicates("sim_session_id").copy()
    for c in ROUND_TO_INT:
        df[c] = (df[c] + 0.5).floordiv(1).astype(int)
    for c in NOT_NEGATIVE:
        df[c] = df[c].clip(lower=0)
    known = df.sim_unit_cost.notna()
    ratio = df.sim_unit_cost.sum() / df.loc[known, "sim_unit_price"].sum()
    df["sim_unit_cost"] = df.sim_unit_cost.fillna(df.sim_unit_price * ratio)
    df = df.fillna({"sim_booking_channel": "Unknown", "sim_review": ""})
    df["sim_review_clean"] = (
        df.sim_review.str.lower()
        .str.replace(r"<[^>]+>|#\w+", " ", regex=True)
        .str.replace(r"[^a-z\s-]", " ", regex=True)
        .str.replace(r"\s+", " ", regex=True).str.strip()
    )
    df["sim_revenue"] = df.sim_quantity * df.sim_unit_price
    df["sim_expense"] = df.sim_quantity * df.sim_unit_cost
    df["sim_profit"] = df.sim_revenue - df.sim_expense
    return df.drop(columns=DROP)
