#!/usr/bin/env bash
# Installs Java 11, Hadoop 3.4.1 (HDFS only) and the Python environment.
# Supports Ubuntu 22.04 (including WSL) and Intel/Apple macOS. Safe to rerun.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
case "$BDA_HOME" in *" "*) echo "BDA_HOME must not contain spaces: $BDA_HOME"; exit 1;; esac
mkdir -p "$BDA_HOME/dl" "$BDA_HOME/hdfs"

echo "== Java 11"
if [ "$(uname)" = "Darwin" ]; then
  if [ ! -x "$JAVA_HOME/bin/java" ]; then
    arch=x64; [ "$(uname -m)" = "arm64" ] && arch=aarch64
    [ -s "$BDA_HOME/dl/jdk11.tgz" ] || curl -fL -o "$BDA_HOME/dl/jdk11.tgz" \
      "https://api.adoptium.net/v3/binary/latest/11/ga/mac/$arch/jdk/hotspot/normal/eclipse"
    mkdir -p "$BDA_HOME/jdk-11"
    tar -xzf "$BDA_HOME/dl/jdk11.tgz" -C "$BDA_HOME/jdk-11" --strip-components 1
  fi
  PY="${PYTHON:-python3.10}"
else
  sudo apt-get update
  sudo apt-get install -y openjdk-11-jdk openssh-server python3-pip python3-venv git wget curl
  sudo service ssh start
  mkdir -p ~/.ssh && chmod 700 ~/.ssh
  [ -f ~/.ssh/id_rsa ] || ssh-keygen -t rsa -P '' -f ~/.ssh/id_rsa
  grep -qxF "$(cat ~/.ssh/id_rsa.pub)" ~/.ssh/authorized_keys 2>/dev/null || cat ~/.ssh/id_rsa.pub >> ~/.ssh/authorized_keys
  chmod 600 ~/.ssh/authorized_keys
  PY="${PYTHON:-python3}"
fi
"$JAVA_HOME/bin/java" -version

echo "== Hadoop 3.4.1"
if [ ! -d "$HADOOP_HOME" ]; then
  url=https://archive.apache.org/dist/hadoop/common/hadoop-3.4.1/hadoop-3.4.1.tar.gz
  tgz="$BDA_HOME/dl/hadoop-3.4.1.tar.gz"
  curl -fL --retry 5 -C - -o "$tgz" "$url" || [ -s "$tgz" ]
  want=$(curl -fsSL "$url.sha512" | grep -oE '[0-9a-f]{128}')
  got=$( (sha512sum "$tgz" 2>/dev/null || shasum -a 512 "$tgz") | cut -d' ' -f1)
  [ "$want" = "$got" ] || { echo "Hadoop checksum mismatch"; exit 1; }
  tar -xzf "$tgz" -C "$BDA_HOME" && mv "$BDA_HOME/hadoop-3.4.1" "$HADOOP_HOME"
fi
for f in core-site.xml hdfs-site.xml; do
  sed "s|@BDA_HOME@|$BDA_HOME|g" "$FITSPARK_ROOT/setup/conf/$f" > "$HADOOP_CONF_DIR/$f"
done
grep -q '^export JAVA_HOME=' "$HADOOP_CONF_DIR/hadoop-env.sh" || echo "export JAVA_HOME=\"$JAVA_HOME\"" >> "$HADOOP_CONF_DIR/hadoop-env.sh"

echo "== Python environment"
[ -x "$BDA_HOME/venv/bin/python" ] || "$PY" -m venv "$BDA_HOME/venv"
"$BDA_HOME/venv/bin/pip" install -q --upgrade pip
"$BDA_HOME/venv/bin/pip" install -q -r "$FITSPARK_ROOT/requirements.txt"

echo "== NameNode format (first time only)"
if [ -d "$BDA_HOME/hdfs/namenode/current" ]; then
  echo "Already formatted - skipping, because formatting again would lose the data."
else
  "$HADOOP_HOME/bin/hdfs" namenode -format -nonInteractive
fi
echo "Done. Next: ./setup/hdfs.sh start"
