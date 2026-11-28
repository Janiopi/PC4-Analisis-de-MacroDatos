#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
spark_dir=${SPARK_HOME:-$(dirname "$(dirname "$(readlink -f "$(command -v spark-submit)")")")}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/classes"
set +u
source "$spark_dir/bin/load-spark-env.sh"
set -u
"${JAVA_HOME:+$JAVA_HOME/bin/}java" -Dscala.usejavacp=true -cp "$spark_dir/jars/*" scala.tools.nsc.Main -d "$work/classes" src/Laboratorio.scala
jar cf "$work/lab.jar" -C "$work/classes" .
export SPARK_LOCAL_IP=127.0.0.1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
spark-submit --master 'local[4]' --driver-memory 2g --conf spark.driver.bindAddress=127.0.0.1 --conf spark.ui.enabled=false --conf spark.sql.shuffle.partitions=8 --conf spark.driver.extraJavaOptions=-XX:ActiveProcessorCount=4 --conf spark.hadoop.fs.defaultFS=file:/// --class Laboratorio "$work/lab.jar"
