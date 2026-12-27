# PART CODE: <write the code your instructor gave you for Part 5>
"""Steps 5.2 to 5.5: Spark Structured Streaming over CSV files that arrive in HDFS.

    python streaming/stream.py console                  print arriving rows
    python streaming/stream.py window --output update   units by location and 30 days
    python streaming/stream.py window --output append
    python streaming/stream.py store                    windows to Parquet, with a checkpoint
    python streaming/stream.py predict                  join the lookup table and predict calories

Add --once to process everything that is waiting and stop.
Add --name <x> to use a new checkpoint and output folder.
"""
import argparse

from pyspark.ml import PipelineModel
from pyspark.sql import functions as F

from fitspark import config
from fitspark.session import get_spark

BASE = f"{config.HDFS_BASE}/stream"
# Must be in the same order as the columns written by split_stream.py.
SCHEMA = """sim_session_id STRING, sim_session_ts TIMESTAMP, sim_branch_id STRING, sim_quantity INT,
session_duration_hours DOUBLE, experience_level INT, workout_frequency_days_week INT, age DOUBLE,
weight_kg DOUBLE, height_m DOUBLE, max_bpm DOUBLE, avg_bpm DOUBLE, resting_bpm DOUBLE,
fat_percentage DOUBLE, water_intake_liters DOUBLE, burns_calories_per_30_min DOUBLE, sets INT,
reps DOUBLE, workout_type STRING, gender STRING, difficulty_level STRING, calories_burned DOUBLE"""


def windowed(rows, branches):
    """Units by city in 30-day windows. Rows more than 7 days late may be dropped."""
    return (
        rows.withWatermark("sim_session_ts", "7 days")
        .join(F.broadcast(branches), "sim_branch_id", "left")
        .groupBy(F.window("sim_session_ts", "30 days"), "sim_city")
        .agg(F.sum("sim_quantity").alias("units"), F.count("*").alias("sessions"))
        .select(F.col("window.start").alias("start"), F.col("window.end").alias("end"),
                "sim_city", "units", "sessions")
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["console", "window", "store", "predict"])
    ap.add_argument("--output", choices=["update", "append"], default="update")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--name", default="windows")
    args = ap.parse_args()

    spark = get_spark(f"fitspark-stream-{args.mode}")
    branches = spark.read.csv(f"{config.HDFS_BASE}/raw/branches.csv", header=True, inferSchema=True).select(
        "sim_branch_id", "sim_city", "sim_capacity")
    rows = (spark.readStream.schema(SCHEMA).option("header", True)
            .option("maxFilesPerTrigger", 1).csv(f"{BASE}/in"))

    if args.mode == "console":
        out, mode = rows.select("sim_session_id", "sim_session_ts", "sim_branch_id", "workout_type", "calories_burned"), "append"
    elif args.mode == "window":
        out, mode = windowed(rows, branches), args.output
    elif args.mode == "store":
        out, mode = windowed(rows, branches), "append"
    else:
        model = PipelineModel.load(f"{config.HDFS_BASE}/models/regression")
        out = model.transform(rows.join(F.broadcast(branches), "sim_branch_id", "left")).select(
            "sim_session_id", "sim_city", "workout_type", "calories_burned", F.round("prediction", 1).alias("predicted"))
        mode = "append"

    writer = out.writeStream.outputMode(mode)
    if args.mode == "store":
        writer = (writer.format("parquet").option("path", f"{BASE}/out/{args.name}")
                  .option("checkpointLocation", f"{BASE}/checkpoint/{args.name}"))
    else:
        writer = writer.format("console").option("truncate", False).option("numRows", 8)
    writer = writer.trigger(availableNow=True) if args.once else writer.trigger(processingTime="2 seconds")
    query = writer.start()
    try:
        query.awaitTermination()
    except KeyboardInterrupt:
        query.stop()

    if args.mode == "store":
        saved = spark.read.parquet(f"{BASE}/out/{args.name}")
        keys = saved.select("start", "sim_city").distinct().count()
        print(f"stored rows: {saved.count()}, different window and city pairs: {keys}")
    spark.stop()


if __name__ == "__main__":
    main()
