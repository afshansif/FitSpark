#!/usr/bin/env bash
# Puts the generated tables into HDFS and exercises each command from step 1.5.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/../setup/env.sh"
base="/user/$(whoami)/fitspark"
run() { echo "\$ $*"; "$@"; }
run hdfs dfs -mkdir -p "$base/raw"
# "put -" reads standard input. HDFS cannot open a local path that contains spaces.
for t in sessions branches plans; do run hdfs dfs -put -f - "$base/raw/$t.csv" < "$FITSPARK_ROOT/data/$t.csv"; done
run hdfs dfs -ls "$base/raw"
run hdfs dfs -cat "$base/raw/branches.csv"
tmp="$(mktemp -d)"
run hdfs dfs -get "$base/raw/branches.csv" "$tmp/branches.csv"
cmp "$tmp/branches.csv" "$FITSPARK_ROOT/data/branches.csv" && echo "get: the copy matches the original"
run hdfs dfs -du -h "$base/raw"
run hdfs fsck "$base/raw" -files -blocks
