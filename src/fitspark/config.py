"""Paths and constants shared by every notebook and script."""
import getpass
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW_CSV = ROOT / "dataset" / "SmartFitnessNutritionAnalyticsDataset.csv"
DATA = ROOT / "data"  # generated files, not in git
SESSIONS_CSV = DATA / "sessions.csv"
BRANCHES_CSV = DATA / "branches.csv"
PLANS_CSV = DATA / "plans.csv"

HDFS = os.environ.get("FITSPARK_HDFS", "hdfs://localhost:9000")
HDFS_BASE = f"{HDFS}/user/{getpass.getuser()}/fitspark"

SEED = 7  # the seed the brief asks for

REG_TARGET = "calories_burned"
CLS_TARGET = "workout_type"
