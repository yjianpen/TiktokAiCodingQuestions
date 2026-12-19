#!/usr/bin/env bash
# Compile and run without Maven or Gradle (JDK 17+).
#   ./build.sh           compile only
#   ./build.sh test      compile and run the tests
#   ./build.sh run ARGS  compile and run Main, e.g. ./build.sh run --users 2000
set -euo pipefail
cd "$(dirname "$0")"
rm -rf out && mkdir -p out
javac -d out $(find src test -name '*.java')
case "${1:-}" in
  test) java -cp out hongbao.TestRunner ;;
  run)  shift; java -cp out hongbao.Main "$@" ;;
  *)    echo "compiled to out/" ;;
esac
