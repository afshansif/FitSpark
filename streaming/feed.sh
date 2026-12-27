#!/usr/bin/env bash
# PART CODE: <write the code your instructor gave you for Part 5>
# Step 5.1b: copy the CSV files into the HDFS folder one at a time.
#   ./streaming/feed.sh [seconds between files] [first file] [last file]
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/../setup/env.sh"
wait="${1:-3}"; first="${2:-1}"; last="${3:-9999}"
base="/user/$(whoami)/fitspark/stream"
hdfs dfs -mkdir -p "$base/in" "$base/staging"
for f in "$FITSPARK_ROOT"/data/stream/part_*.csv; do
  name="$(basename "$f")"; n=$((10#$(echo "$name" | tr -dc 0-9)))
  if [ "$n" -lt "$first" ] || [ "$n" -gt "$last" ]; then continue; fi
  # Upload next door, then rename: Spark must never see a half-written file.
  hdfs dfs -put -f - "$base/staging/$name" < "$f"
  hdfs dfs -mv "$base/staging/$name" "$base/in/$name"
  echo "$(date +%T) sent $name"
  sleep "$wait"
done
hdfs dfs -ls "$base/in"
