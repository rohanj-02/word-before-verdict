#!/usr/bin/env bash
# Laptop smoke test: no API keys, no GPU, no network. Takes about half a minute.
#
#   scripts/smoke_test.sh        uses .venv/bin/python (from ./setup.sh or uv sync), else python3 on PATH;
#                                PYTHON=/path/to/python overrides
#
# It works in a throwaway copy of the code, so your runs/judgebias.db and results/ are never touched.
# What it checks, end to end through the CLI:
#   1. presets and the call estimate load
#   2. the mock-judge demo (a fake judge with planted biases) runs the whole pipeline and reports
#   3. a run the team committed to results/ (J3, Gemma 4 26B on all four benchmarks) loads offline
#      with today's code and its report has rows for every benchmark
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PY="${PYTHON:-}"
if [ -z "$PY" ]; then
  if [ -x .venv/bin/python ]; then PY="$ROOT/.venv/bin/python"; else PY="$(command -v python3 || true)"; fi
fi
[ -n "$PY" ] || { echo "smoke: no Python found. Run ./setup.sh (or uv sync) first." >&2; exit 1; }

SHARED_RUN="results/sharma-pradyumn/20261126-0234-google-gemma-4-26b-a4b-it-3ad7d442"   # J3 in results/README.md
[ -f "$SHARED_RUN/metrics.json" ] || {
  echo "smoke: missing $SHARED_RUN. A sparse clone must include that folder." >&2; exit 1; }

fingerprint() {   # what this test must leave unchanged in the repo
  git status --porcelain 2>/dev/null || true
  if [ -f runs/judgebias.db ]; then cksum < runs/judgebias.db; fi
}
BEFORE="$(fingerprint)"

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
cp -R judgebias configs data "$WORK/"
mkdir -p "$WORK/runs" "$WORK/$(dirname "$SHARED_RUN")"
cp -R "$SHARED_RUN" "$WORK/$SHARED_RUN"
cd "$WORK"
export JUDGEBIAS_AUTHOR=smoke-test PYTHONDONTWRITEBYTECODE=1

cli() { "$PY" -m judgebias.cli "$@"; }
step() { printf '==> %s\n' "$*"; }
expect() {   # expect PATTERN WHAT: fail with the output tail unless out.txt matches
  grep -Eq -- "$1" out.txt || {
    echo "smoke FAILED at: $2 (expected /$1/ in the output)" >&2; tail -20 out.txt >&2; exit 1; }
}

step "presets"
cli presets > out.txt;                                   expect '^demo_mock ' "listing presets"
step "estimate configs/smoke_mock.json"
cli estimate configs/smoke_mock.json > out.txt;          expect '"total": [0-9]+' "estimating calls"
step "mock-judge demo run"
JUDGEBIAS_NO_SYNC=1 cli run --preset demo_mock > out.txt; expect '^run #1 done' "running the demo"
step "report of the demo run"
cli report 1 --json demo-metrics.json > out.txt;         expect '^llmbar +all +position' "reporting the demo"
[ -s demo-metrics.json ] || { echo "smoke FAILED: report --json wrote nothing" >&2; exit 1; }
step "load the shared run from results/"
cli sync > out.txt;                                      expect 'loaded 1 new runs' "loading results/"
cli sync > out.txt;                                      expect 'loaded 0 new runs' "loading results/ again"
cli list > out.txt;                                      expect '^#2 +done .*Gemma 4 26B' "listing runs"
step "report of the shared run"
cli report 2 > out.txt
for ds in llmbar mtbench judgebench rewardbench; do expect "^$ds +all " "report rows for $ds"; done

cd "$ROOT"
[ "$(fingerprint)" = "$BEFORE" ] || { echo "smoke FAILED: the repo's files or runs/judgebias.db changed" >&2; exit 1; }
echo "smoke test passed"
