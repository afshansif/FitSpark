#!/usr/bin/env bash
# PART CODE: <write the code your instructor gave you for Part 6>
# Step 6.5: close an HDFS folder and show that the user "guest" is refused.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/../setup/env.sh"
dir="/user/$(whoami)/fitspark/private"
hdfs dfs -mkdir -p "$dir"
hdfs dfs -put -f - "$dir/plans.csv" < "$FITSPARK_ROOT/data/plans.csv"
hdfs dfs -chmod 700 "$dir"
hdfs dfs -ls -d "$dir"
echo "\$ HADOOP_USER_NAME=guest hdfs dfs -ls $dir"
if HADOOP_USER_NAME=guest hdfs dfs -ls "$dir"; then echo "PROBLEM: guest was allowed in"; exit 1; fi
echo "Refused, as expected."
echo "This is not real security: guest is only a name in a variable. Anyone can set"
echo "HADOOP_USER_NAME=$(whoami) and get in. Proving identity needs Kerberos."
