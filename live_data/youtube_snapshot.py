# PART CODE: <write the code your instructor gave you for Part 7>
"""Step 7.7: save a dated snapshot of a YouTube channel, 20 videos and their comments with TextBlob scores.

    export YOUTUBE_API_KEY=...            never write the key in a file
    python live_data/youtube_snapshot.py @ChannelHandle
"""
import os
import sys
from datetime import datetime

import pandas as pd
import requests
from textblob import TextBlob

from fitspark import config

API = "https://www.googleapis.com/youtube/v3"


def get(path, **params):
    r = requests.get(f"{API}/{path}", params={**params, "key": os.environ["YOUTUBE_API_KEY"]}, timeout=30)
    if r.status_code != 200:
        # Not raise_for_status(): its message includes the address, and so the key.
        raise RuntimeError(f"YouTube answered {r.status_code} for {path}")
    return r.json()


def score(text: str) -> dict:
    s = TextBlob(text).sentiment
    label = "Positive" if s.polarity > 0.1 else "Negative" if s.polarity < -0.1 else "Neutral"
    return {"polarity": s.polarity, "subjectivity": s.subjectivity, "sentiment": label,
            "tone": "Subjective" if s.subjectivity > 0.5 else "Objective"}


def snapshot(handle: str, n_videos: int = 20):
    found = get("channels", part="snippet,statistics,contentDetails", forHandle=handle).get("items")
    if not found:
        raise RuntimeError(f"Channel not found: {handle}")
    ch = found[0]
    channel = pd.DataFrame([{"channel": ch["snippet"]["title"], **ch["statistics"]}])
    uploads = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    ids = [i["contentDetails"]["videoId"] for i in
           get("playlistItems", part="contentDetails", playlistId=uploads, maxResults=n_videos)["items"]]
    videos = pd.DataFrame([{
        "video_id": v["id"], "link": f"https://www.youtube.com/watch?v={v['id']}", "title": v["snippet"]["title"],
        "published": v["snippet"]["publishedAt"], "views": int(v["statistics"].get("viewCount", 0)),
        "likes": int(v["statistics"].get("likeCount", 0)), "comments": int(v["statistics"].get("commentCount", 0)),
    } for v in get("videos", part="snippet,statistics", id=",".join(ids))["items"]])
    rows = []
    for vid in ids:
        try:
            items = get("commentThreads", part="snippet", videoId=vid, maxResults=50, textFormat="plainText")["items"]
        except RuntimeError as e:  # usually 403: comments are turned off
            print("skipped", vid, "-", e)
            continue
        for i in items:
            c = i["snippet"]["topLevelComment"]["snippet"]  # the author's name is deliberately not kept
            rows.append({"video_id": vid, "published": c["publishedAt"], "text": c["textDisplay"],
                         "likes": c["likeCount"], **score(c["textDisplay"])})
    return channel, videos, pd.DataFrame(rows)


def main():
    if len(sys.argv) != 2 or "YOUTUBE_API_KEY" not in os.environ:
        sys.exit(__doc__)
    out = config.DATA / "youtube"
    out.mkdir(parents=True, exist_ok=True)
    now = datetime.now()
    for name, t in zip(("channel", "videos", "comments"), snapshot(sys.argv[1])):
        path = out / f"{now:%Y-%m-%d_%H%M}_{name}.csv"
        t.assign(snapshot_time=now.isoformat(timespec="seconds")).to_csv(path, index=False)
        print(path, len(t), "rows")


if __name__ == "__main__":
    main()
