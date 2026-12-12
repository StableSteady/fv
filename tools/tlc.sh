#!/usr/bin/env bash
# Run TLC on one spec + config without leaving files next to the spec.
#
#   tools/tlc.sh spec/Spec.tla spec/Spec.cfg [extra TLC args, e.g. -dump dot,actionlabels out.dot]
#
# Uses tools/vendor/tla2tools.jar unless TLA_TOOLS_JAR is set.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
jar="${TLA_TOOLS_JAR:-$here/vendor/tla2tools.jar}"
if [[ $# -lt 2 ]]; then
  echo "usage: $0 Spec.tla Spec.cfg [extra TLC args]" >&2
  exit 2
fi
spec="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
cfg="$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"
shift 2

meta="$(mktemp -d)"
trap 'rm -rf "$meta"' EXIT
cd "$(dirname "$spec")"
java -XX:+UseParallelGC -cp "$jar" tlc2.TLC -workers auto -noGenerateSpecTE \
  -metadir "$meta" -config "$cfg" "$@" "$spec"
