# Source this file before any work:  source setup/env.sh
# Everything lives under BDA_HOME, which must not contain spaces (Hadoop breaks on them).
export BDA_HOME="${BDA_HOME:-$HOME/bda}"
if [ "$(uname)" = "Darwin" ]; then
  export JAVA_HOME="${FITSPARK_JAVA_HOME:-$BDA_HOME/jdk-11/Contents/Home}"
else
  export JAVA_HOME="${FITSPARK_JAVA_HOME:-/usr/lib/jvm/java-11-openjdk-$(dpkg --print-architecture 2>/dev/null || echo amd64)}"
fi
export HADOOP_HOME="$BDA_HOME/hadoop"
export HADOOP_CONF_DIR="$HADOOP_HOME/etc/hadoop"
export PATH="$BDA_HOME/venv/bin:$JAVA_HOME/bin:$HADOOP_HOME/bin:$HADOOP_HOME/sbin:$PATH"
export PYSPARK_PYTHON="$BDA_HOME/venv/bin/python"
export PYSPARK_DRIVER_PYTHON="$BDA_HOME/venv/bin/python"
export SPARK_LOCAL_IP=127.0.0.1
if [ -n "${BASH_SOURCE:-}" ]; then _here="${BASH_SOURCE[0]}"; else _here="$0"; fi
FITSPARK_ROOT="$(cd "$(dirname "$_here")/.." && pwd)"; export FITSPARK_ROOT
export PYTHONPATH="$FITSPARK_ROOT/src${PYTHONPATH:+:$PYTHONPATH}"
unset _here
