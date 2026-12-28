# PART CODE: <write the code your instructor gave you for Part 7>
"""Step 7.7 without an API key: save a dated snapshot of public YouTube channels from their RSS feeds.

    python live_data/youtube_feed.py                      three fitness channels
    python live_data/youtube_feed.py UC... UC...          other channel IDs

The feed gives the 15 newest videos of a channel with their views and likes. It does not contain comments, so the
sentiment here is about the video titles. For comments use youtube_snapshot.py, which needs an API key.
Each run adds a new dated file; old snapshots are never changed.
"""
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

import pandas as pd
import requests
from textblob import TextBlob

from fitspark import config

FEED = "https://www.youtube.com/feeds/videos.xml"
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015",
      "m": "http://search.yahoo.com/mrss/"}
CHANNELS = ["UCe0TLA0EsQbE-MjuHXevj2A",  # ATHLEAN-X
            "UC68TLK0mAEzUyHx5x5k-S1Q",  # Jeff Nippard
            "UCFKE7WVJfvaHW5q283SxchA"]  # Yoga With Adriene


def score(text: str) -> dict:
    s = TextBlob(text).sentiment
    return {"polarity": s.polarity, "subjectivity": s.subjectivity,
            "sentiment": "Positive" if s.polarity > 0.1 else "Negative" if s.polarity < -0.1 else "Neutral",
            "tone": "Subjective" if s.subjectivity > 0.5 else "Objective"}


def parse(xml: str) -> pd.DataFrame:
    feed = ET.fromstring(xml)
    rows = []
    for e in feed.findall("a:entry", NS):
        vid, title = e.findtext("yt:videoId", None, NS), e.findtext("a:title", None, NS)
        views = e.find(".//m:statistics", NS)
        likes = e.find(".//m:starRating", NS)
        rows.append({"channel": feed.findtext("a:title", None, NS), "video_id": vid,
                     "link": f"https://www.youtube.com/watch?v={vid}", "title": title,
                     "published": e.findtext("a:published", None, NS),
                     "views": None if views is None else int(views.get("views")),
                     "likes": None if likes is None else int(likes.get("count")), **score(title)})
    return pd.DataFrame(rows)


def fetch(channel_id: str) -> pd.DataFrame:
    r = requests.get(FEED, params={"channel_id": channel_id}, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"YouTube answered {r.status_code} for channel {channel_id}")
    return parse(r.text)


def main():
    out = config.DATA / "youtube"
    out.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    videos = pd.concat([fetch(c) for c in (sys.argv[1:] or CHANNELS)], ignore_index=True)
    path = out / f"{now:%Y-%m-%d_%H%M}_feed.csv"
    videos.assign(snapshot_time=now.isoformat(timespec="seconds")).to_csv(path, index=False)
    print(path.name, len(videos), "videos")
    print(videos.groupby("channel").agg(videos=("video_id", "count"), views=("views", "sum"), likes=("likes", "sum")))
    print(videos.sentiment.value_counts().to_dict())


if __name__ == "__main__":
    main()
