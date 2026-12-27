"""Backend of the Flutter web app: summary figures and live predictions from the Spark models.

    python apps/api.py        http://127.0.0.1:8000

If webapp/build/web exists, the web app is served from the same address.
"""
import json
import logging

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pyspark.sql import functions as F

from fitspark import config
from fitspark.features import CLS_CATEGORICAL, CLS_NUMERIC, REG_CATEGORICAL, REG_NUMERIC
from fitspark.predict import CHOICES, FIELDS, Predictor, validate
from fitspark.session import get_spark

log = logging.getLogger("fitspark.api")


def summarise(df) -> dict:
    """All dashboard figures, worked out once at start-up from the clean sessions."""
    df = df.cache()

    def table(key, *aggs, order=None):
        return [r.asDict() for r in df.groupBy(key).agg(*aggs).orderBy(key if order is None else order).collect()]

    sessions, kcal = F.count("*").alias("sessions"), F.avg("calories_burned").alias("avg_kcal")
    hours = F.avg("session_duration_hours").alias("avg_hours")
    metrics = {n: json.loads((config.ROOT / f"docs/metrics/{n}.json").read_text()) for n in ("regression", "classification")}
    return {
        "totals": df.agg(sessions, kcal, hours, F.avg("avg_bpm").alias("avg_bpm")).first().asDict(),
        "by_workout": table("workout_type", sessions, kcal, hours),
        "by_level": table("experience_level", sessions, kcal, hours),
        "by_month": table(F.date_format("sim_session_ts", "yyyy-MM").alias("month"), sessions, order="month"),
        "by_city": table("sim_city", sessions, F.sum("sim_revenue").alias("revenue"), F.sum("sim_profit").alias("profit"),
                         order=F.desc("revenue")),
        "models": metrics,
    }


def create_app(predictor, summary) -> FastAPI:
    app = FastAPI(title="FitSpark API")

    def checked(values, needed):
        try:
            return validate(values, needed)
        except ValueError as e:
            raise HTTPException(422, str(e)) from None

    @app.get("/api/summary")
    def get_summary():
        return summary

    @app.get("/api/fields")
    def get_fields():
        numbers = {n: dict(zip(("label", "min", "max", "default"), v)) for n, v in FIELDS.items()}
        return {"numbers": numbers, "choices": CHOICES,
                "calories": REG_CATEGORICAL + REG_NUMERIC, "workout": CLS_CATEGORICAL + CLS_NUMERIC}

    @app.post("/api/predict/calories")
    def calories(values: dict):
        return {"calories": round(predictor.calories(checked(values, REG_NUMERIC + REG_CATEGORICAL)), 1)}

    @app.post("/api/predict/workout")
    def workout(values: dict, model: str = "forest"):
        if model not in ("forest", "logistic"):
            raise HTTPException(422, "model must be forest or logistic")
        probs = predictor.workout(checked(values, CLS_NUMERIC + CLS_CATEGORICAL), model)
        return {"workout_type": max(probs, key=probs.get), "probabilities": probs}

    web = config.ROOT / "webapp" / "build" / "web"
    if web.exists():
        app.mount("/", StaticFiles(directory=web, html=True), name="web")
    return app


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    spark = get_spark("fitspark-api")
    clean = spark.read.parquet(f"{config.HDFS_BASE}/clean/sessions")
    uvicorn.run(create_app(Predictor(spark), summarise(clean)), host="127.0.0.1", port=8000)
