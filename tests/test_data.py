import numpy as np
import pandas as pd

from fitspark import cleaning, config
from fitspark.enrich import N_DUPLICATES, enrich
from fitspark.features import CLS_CATEGORICAL, CLS_NUMERIC, LEAKS, REG_CATEGORICAL, REG_NUMERIC


def test_enrich_is_repeatable_and_leaves_real_columns_alone(raw, sessions):
    pd.testing.assert_frame_equal(sessions, enrich(raw))
    real = sessions[[c for c in sessions if not c.startswith("sim_")]].iloc[: len(raw)]
    assert np.array_equal(real.age.to_numpy(), raw["Age"].to_numpy())
    assert real.shape == raw.shape


def test_brief_requirements(sessions):
    assert len(sessions) >= 10_000
    assert sessions.sim_session_ts.dt.year.nunique() >= 3
    assert sessions.sim_city.nunique() >= 5


def test_pandas_and_spark_cleaning_agree(sessions, spark, tmp_path):
    path = tmp_path / "s.csv"
    sessions.to_csv(path, index=False)
    p = cleaning.clean_pandas(pd.read_csv(path)).sort_values("sim_session_id").reset_index(drop=True)
    s = cleaning.clean_spark(spark.read.csv(f"file://{path}", header=True, inferSchema=True)).toPandas()
    s = s.sort_values("sim_session_id").reset_index(drop=True)
    assert len(p) == len(s) == len(sessions) - N_DUPLICATES
    for col in ["sim_unit_cost", "sim_profit", "sugar_g", "experience_level", "sets"]:
        np.testing.assert_allclose(p[col].astype(float), s[col].astype(float), err_msg=col)
    assert (p.sim_review_clean == s.sim_review_clean).all()
    assert (p.sim_booking_channel == s.sim_booking_channel).all()


def test_models_never_see_simulated_or_leaking_columns():
    used = REG_NUMERIC + REG_CATEGORICAL + CLS_NUMERIC + CLS_CATEGORICAL
    assert not [c for c in used if c.startswith("sim_") or c in LEAKS]
    assert config.REG_TARGET not in REG_NUMERIC and config.CLS_TARGET not in CLS_CATEGORICAL
