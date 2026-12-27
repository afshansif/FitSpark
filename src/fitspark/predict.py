"""Loads the saved models and predicts for one session. Used by the API and the Gradio apps."""
from pyspark.ml import PipelineModel
from pyspark.sql import SparkSession

from . import config
from .features import CLS_NUMERIC

CLASSES = ["Cardio", "HIIT", "Strength", "Yoga"]  # alphabetical, as in notebook 06

# name -> (label, lowest, highest, default); limits follow the range of the training data
FIELDS = {
    "session_duration_hours": ("Duration (hours)", 0.4, 2.1, 1.25),
    "experience_level": ("Experience level", 1, 3, 2),
    "workout_frequency_days_week": ("Days per week", 2, 5, 3),
    "age": ("Age", 18, 60, 30),
    "weight_kg": ("Weight (kg)", 39, 131, 72),
    "height_m": ("Height (m)", 1.49, 2.01, 1.72),
    "max_bpm": ("Highest heart rate", 159, 200, 180),
    "avg_bpm": ("Average heart rate", 119, 170, 143),
    "resting_bpm": ("Resting heart rate", 49, 75, 62),
    "fat_percentage": ("Body fat (%)", 11, 35, 26),
    "water_intake_liters": ("Water (litres)", 1.4, 3.8, 2.6),
    "burns_calories_per_30_min": ("Exercise burn rate (kcal per 30 min)", 128, 382, 345),
    "sets": ("Sets", 3, 5, 4),
    "reps": ("Reps", 4, 31, 20),
    "calories_burned": ("Calories burned", 320, 2900, 1280),
    "physical_exercise": ("Physical exercise score", 0, 4.1, 0),
    "calories": ("Calories eaten", 780, 3650, 2000),
    "proteins": ("Protein (g)", 55, 186, 100),
}
CHOICES = {
    "workout_type": CLASSES,
    "gender": ["Female", "Male"],
    "difficulty_level": ["Beginner", "Intermediate", "Advanced"],
    "body_part": ["Abs", "Arms", "Back", "Chest", "Forearms", "Legs", "Shoulders"],
}


def validate(values: dict, needed: list) -> dict:
    """Checks every needed field and raises ValueError with a message for the user."""
    out = {}
    for name in needed:
        value = values.get(name)
        if name in CHOICES:
            if value not in CHOICES[name]:
                raise ValueError(f"{name} must be one of: {', '.join(CHOICES[name])}")
            out[name] = value
            continue
        label, low, high, _ = FIELDS[name]
        try:
            number = float(value)
        except (TypeError, ValueError):
            raise ValueError(f"{label} must be a number") from None
        if not low <= number <= high:  # also refuses NaN
            raise ValueError(f"{label} must be between {low} and {high}")
        out[name] = number
    if "avg_bpm" in out and out["avg_bpm"] > out["max_bpm"]:
        raise ValueError("Average heart rate cannot be above the highest heart rate")
    return out


class Predictor:
    def __init__(self, spark: SparkSession, names=("regression", "logistic", "forest")):
        self.spark = spark
        self.models = {n: PipelineModel.load(f"{config.HDFS_BASE}/models/{n}") for n in names}

    def _row(self, model, values):
        return self.models[model].transform(self.spark.createDataFrame([values])).first()

    def calories(self, values: dict) -> float:
        return float(self._row("regression", values)["prediction"])

    def workout(self, values: dict, model: str) -> dict:
        """{workout type: probability}"""
        return dict(zip(CLASSES, map(float, self._row(model, values)["probability"])))


__all__ = ["CHOICES", "CLASSES", "CLS_NUMERIC", "FIELDS", "Predictor", "validate"]
