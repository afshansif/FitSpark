"""The cloud scripts and the API, tested without a cloud account, HDFS or trained models."""
import importlib.util
import sys

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from fitspark import config
from fitspark.predict import CHOICES, FIELDS, validate


def load(path):
    name = "t_" + path.replace("/", "_").removesuffix(".py")
    spec = importlib.util.spec_from_file_location(name, config.ROOT / path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


VALID = {**{k: v[3] for k, v in FIELDS.items()}, **{k: v[0] for k, v in CHOICES.items()}}


class FakePredictor:
    def calories(self, values):
        return 1234.56

    def workout(self, values, model):
        return {"Cardio": 0.1, "HIIT": 0.6, "Strength": 0.2, "Yoga": 0.1}


@pytest.fixture
def client():
    return TestClient(load("apps/api.py").create_app(FakePredictor(), {"totals": {}}))


def test_defaults_are_valid():
    validate(VALID, list(VALID))


def test_api_predicts(client):
    assert client.post("/api/predict/calories", json=VALID).json() == {"calories": 1234.6}
    assert client.post("/api/predict/workout", json=VALID).json()["workout_type"] == "HIIT"


@pytest.mark.parametrize("change", [{"age": "old"}, {"age": 500}, {"age": None}, {"age": "nan"},
                                    {"gender": "x"}, {"avg_bpm": 170, "max_bpm": 160}])
def test_api_refuses_bad_input(client, change):
    r = client.post("/api/predict/calories", json={**VALID, **change})
    assert r.status_code == 422 and isinstance(r.json()["detail"], str)


def test_summary_adds_up(sessions, spark):
    from fitspark import cleaning
    p = cleaning.clean_pandas(sessions.head(300))
    cols = ["workout_type", "experience_level", "sim_session_ts", "sim_city", "sim_revenue", "sim_profit",
            "calories_burned", "session_duration_hours", "avg_bpm"]
    s = load("apps/api.py").summarise(spark.createDataFrame(p[cols]))
    assert s["totals"]["sessions"] == 300
    for table in ("by_workout", "by_level", "by_month", "by_city"):
        assert sum(row["sessions"] for row in s[table]) == 300
    revenue = [row["revenue"] for row in s["by_city"]]
    assert revenue == sorted(revenue, reverse=True) and sum(revenue) == pytest.approx(p.sim_revenue.sum())


def test_etl_is_safe_to_rerun(sessions):
    if not config.BRANCHES_CSV.exists():
        pytest.skip("run python -m fitspark.enrich first")
    etl = load("bigquery/etl.py")
    rows = sessions.head(500)
    changed = rows.head(1).assign(sim_quantity=99)
    once, twice = etl.normalise(rows), etl.normalise(pd.concat([rows, rows, changed]))
    assert len(once["sessions"]) == len(twice["sessions"]) == 500
    t = twice["sessions"].set_index("sim_session_id").sim_quantity
    assert t[rows.sim_session_id.iloc[0]] == 99


def test_combine_clean_explode():
    m = load("bigquery/combine_sources.py")
    a = pd.DataFrame({"Session ID": ["1"], "Date": ["2023-01-01"], "City": ["Lahore"], "Calories Burned": [100],
                      "Muscles": ["Back, Core"], "Channel": ["App"]})
    b = pd.DataFrame({"Session ID": ["2"], "Date": ["2024-01-01"], "city ": [" LAHORE"], "calories_burned": [200],
                      "Muscles": ["Legs"]})
    c = m.clean(m.combine([a, b]))
    assert c.city.tolist() == ["Lahore", "Lahore"] and c.channel.tolist() == ["App", "Unknown"]
    assert m.explode(c).muscle.tolist() == ["Back", "Core", "Legs"]


def test_youtube_skips_closed_comments_and_hides_the_key(monkeypatch):
    yt = load("live_data/youtube_snapshot.py")
    monkeypatch.setenv("YOUTUBE_API_KEY", "SECRET")

    class Reply:
        def __init__(self, code, body=None):
            self.status_code, self.body = code, body

        def json(self):
            return self.body

    def fake(url, params, timeout):
        path = url.rsplit("/", 1)[1]
        if path == "commentThreads" and params["videoId"] == "off":
            return Reply(403)
        return Reply(200, {
            "channels": {"items": [{"snippet": {"title": "Gym"}, "statistics": {"viewCount": "5"},
                                    "contentDetails": {"relatedPlaylists": {"uploads": "U"}}}]},
            "playlistItems": {"items": [{"contentDetails": {"videoId": v}} for v in ("on", "off")]},
            "videos": {"items": [{"id": v, "snippet": {"title": v, "publishedAt": "x"}, "statistics": {}} for v in ("on", "off")]},
            "commentThreads": {"items": [{"snippet": {"topLevelComment": {"snippet": {
                "publishedAt": "x", "textDisplay": "great workout", "likeCount": 1}}}}]},
        }[path])

    monkeypatch.setattr(yt.requests, "get", fake)
    _, videos, comments = yt.snapshot("@gym")
    assert len(videos) == 2 and comments.sentiment.tolist() == ["Positive"]
    monkeypatch.setattr(yt.requests, "get", lambda *a, **k: Reply(500))
    with pytest.raises(RuntimeError) as e:
        yt.snapshot("@gym")
    assert "SECRET" not in str(e.value)


def test_sql_files_are_split_into_queries():
    run = load("bigquery/run_sql.py")
    sql = config.ROOT / "bigquery" / "sql"
    taxi = run.queries((sql / "taxi.sql").read_text(), "my-project", "2018-03")
    own = run.queries((sql / "own_data.sql").read_text(), "my-project", "2018-03")
    assert [t.split(".")[0] for t, _ in taxi] == [str(i) for i in range(1, 11)]
    assert [t.split(".")[0] for t, _ in own] == ["A", "B", "C"]
    for _, q in taxi + own:
        assert q.startswith(("SELECT", "WITH")) and ";" not in q
        assert "PROJECT_ID" not in q and "MONTH_START" not in q
    assert "'2018-03-01'" in taxi[0][1]
    with pytest.raises(ValueError):
        run.queries("", "bad`name", "2018-03")


def test_youtube_feed_is_read_without_a_key():
    feed = load("live_data/youtube_feed.py")
    video = """<entry><yt:videoId>{}</yt:videoId><title>{}</title><published>2026-01-01T00:00:00+00:00</published>
      <media:group><media:community>{}</media:community></media:group></entry>"""
    numbers = '<media:starRating count="5"/><media:statistics views="100"/>'
    t = feed.parse("""<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/"
      xmlns="http://www.w3.org/2005/Atom"><title>Gym</title>""" + video.format("a1", "Great workout", numbers)
                   + video.format("b2", "Leg day", "") + "</feed>")
    assert t.video_id.tolist() == ["a1", "b2"] and set(t.channel) == {"Gym"}
    assert t.views[0] == 100 and t.likes[0] == 5 and pd.isna(t.views[1])
    assert t.sentiment.tolist() == ["Positive", "Neutral"]


def test_dashboard_rows_keep_the_totals(sessions, tmp_path, monkeypatch):
    from fitspark import cleaning
    dash, clean = load("scripts/build_dashboard.py"), cleaning.clean_pandas(sessions)
    p = dash.payload(clean)
    assert len(p["time"]) == len(clean) and len(p["places"]) == len(p["lists"]["city"])
    assert sum(r[7] for r in p["time"]) == clean.sim_revenue.sum()
    first = p["time"][0]
    assert p["lists"]["city"][first[1]] == clean.sim_city.iloc[0]
    assert p["lists"]["exercise"][first[5]] == clean.name_of_exercise.iloc[0]
    small = dash.totals(p)
    for table in ("time", "mix", "exercise"):
        assert len(small[table]) < len(clean) / 10
        for col in (6, 7, 8, 9):
            assert sum(r[col] for r in small[table]) == sum(r[col] for r in p["time"])
