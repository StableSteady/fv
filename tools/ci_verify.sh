#!/usr/bin/env bash
# CI entry point for the model and the conformance test.
#
#   tools/ci_verify.sh [path/to/verify.env]      (default: spec/verify.env)
#
# verify.env is a shell file with these settings (see example/verify.env):
#   SPEC        the TLA+ spec
#   BASE_CFG    its base config (constants the matrix overrides must exist here)
#   MATRIX      matrix.json: environments, variants and expected outcomes; must
#               contain a variant named "correct" (the real handlers)
#   CASES       committed step() case table (output of extract_step_cases.py)
#   VIEW, APPLY, ONLY_IF, FLATTEN   arguments for extract_step_cases.py
#               (APPLY and ONLY_IF are space-separated lists)
#   CPP_TEST_CMD  optional: command that runs the C++ replay test on $CASES
#
# Fails when: a variant's result differs from its "expect" in the matrix; the
# step() cases regenerated from the model differ from the committed table (the
# spec changed: regenerate, review the diff, commit); or the C++ test fails.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
conf="${1:-$root/spec/verify.env}"
# shellcheck disable=SC1090
source "$conf"
cd "$root"

jar="${TLA_TOOLS_JAR:-$root/tools/vendor/tla2tools.jar}"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

echo "== environments x variants"
python3 tools/run_matrix.py --jar "$jar" --spec "$SPEC" --cfg "$BASE_CFG" \
  --matrix "$MATRIX" --out "$tmp/results" \
  --dump-variant correct --dump-dir "$tmp/graphs"

echo "== step() cases"
graphs=()
for dot in "$tmp"/graphs/*.dot; do
  case "$dot" in *_liveness.dot) continue ;; esac
  graphs+=("$(basename "$dot" .dot)=$dot")
done
args=(--view "$VIEW")
for a in $APPLY; do args+=(--apply "$a"); done
for o in ${ONLY_IF:-}; do args+=(--only-if "$o"); done
if [[ -n "${FLATTEN:-}" ]]; then args+=(--flatten "$FLATTEN"); fi
python3 tools/extract_step_cases.py "${args[@]}" "${graphs[@]}" > "$tmp/cases.json"
if ! diff -q "$CASES" "$tmp/cases.json" >/dev/null; then
  echo "step() cases changed. Regenerate $CASES, review the diff, commit it:"
  diff -u "$CASES" "$tmp/cases.json" | head -60
  exit 1
fi
echo "step() cases unchanged"

if [[ -n "${CPP_TEST_CMD:-}" ]]; then
  echo "== C++ conformance test"
  eval "$CPP_TEST_CMD"
fi
echo "OK"
