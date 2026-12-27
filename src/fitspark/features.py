"""Feature lists for the models.

Left out on purpose:
- every sim_ column: they are generated, so anything learned from them is meaningless;
- cal_balance: it equals calories - calories_burned, so it gives away the regression target;
- expected_burn: an exact product of two columns already used (burn rate and duration).
"""
LEAKS = ["cal_balance"]

REG_NUMERIC = [
    "session_duration_hours", "experience_level", "workout_frequency_days_week", "age", "weight_kg",
    "height_m", "max_bpm", "avg_bpm", "resting_bpm", "fat_percentage", "water_intake_liters",
    "burns_calories_per_30_min", "sets", "reps",
]
REG_CATEGORICAL = ["workout_type", "gender", "difficulty_level"]

# Warning: in the source data, calories are duration x a fixed rate for each workout type and
# level (within about 1%). A classifier that sees calories and duration therefore decodes that
# formula. Without calories it does no better than guessing. Notebook 06 shows both results.
CLS_NUMERIC = REG_NUMERIC + ["calories_burned", "physical_exercise", "calories", "proteins"]
CLS_CATEGORICAL = ["gender", "difficulty_level", "body_part"]
