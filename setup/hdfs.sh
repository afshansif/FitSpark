#!/usr/bin/env bash
# Start, stop or inspect the single-machine HDFS:  ./setup/hdfs.sh start|stop|status
# Starts each daemon directly, so it works without SSH (start-dfs.sh needs SSH to localhost).
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
daemons="namenode datanode secondarynamenode"
case "${1:-}" in
  start)
    for d in $daemons; do hdfs --daemon start "$d" || true; done
    # The NameNode needs a few seconds before it answers.
    for _ in $(seq 1 20); do hdfs dfsadmin -safemode wait 2>/dev/null && break; sleep 2; done
    hdfs dfsadmin -safemode get
    hdfs dfs -mkdir -p "/user/$(whoami)"
    jps ;;
  stop) for d in $daemons; do hdfs --daemon stop "$d"; done ;;
  status) jps; hdfs dfsadmin -report | head -20 ;;
  *) echo "usage: $0 start|stop|status"; exit 2 ;;
esac
