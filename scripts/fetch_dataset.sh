#!/usr/bin/env bash
# Downloads the public source dataset and verifies that it is the exact file used in this project.
set -euo pipefail
cd "$(dirname "$0")/.."
f=dataset/SmartFitnessNutritionAnalyticsDataset.csv
want=4a2e18be0b46241899846399489968a8ca81c77a7f3e5518393680c5a771734a
mkdir -p dataset
[ -f "$f" ] || curl -fL -o "$f" "https://huggingface.co/datasets/Idankhen/SmartFitnessNutritionAnalyticsDataset/resolve/main/Final_data%20.csv"
got=$( (sha256sum "$f" 2>/dev/null || shasum -a 256 "$f") | cut -d' ' -f1)
[ "$got" = "$want" ] || { echo "Checksum mismatch: $f is not the expected file"; exit 1; }
echo "OK: $f"
