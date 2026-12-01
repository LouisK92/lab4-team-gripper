#!/usr/bin/env bash
# Run a workflow locally against the devices of DEVICE_SET and keep the full log.
#
#   tools/run_local.sh <workflow-dir> [workflow args...]
#   tools/run_local.sh w90-mix-test --duration 5 --no-read
#
# The log goes to runs/local/<workflow>_<UTC timestamp>.log (gitignored) and to the terminal.
# The script exits with the workflow's exit code, so callers (and agents) can tell pass from fail.
set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "usage: $0 <workflow-dir> [workflow args...]" >&2
  exit 2
fi

repo="$(cd "$(dirname "$0")/.." && pwd)"
wf="${1%/}"
shift

log_dir="$repo/runs/local"
mkdir -p "$log_dir"
log="$log_dir/${wf}_$(date -u +%Y%m%dT%H%M%SZ).log"

{
  echo "# workflow: $wf"
  echo "# args: $*"
  echo "# started: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "# git: $(git -C "$repo" rev-parse --short HEAD 2>/dev/null || echo none)$(git -C "$repo" diff --quiet 2>/dev/null || echo ' (dirty)')"
} >"$log"

set +e
uv run --env-file "$repo/.env" --directory "$repo/$wf" workflow "$@" 2>&1 | tee -a "$log"
code=${PIPESTATUS[0]}
set -e

echo "# exit code: $code" >>"$log"
echo "log: $log (exit code $code)"
exit "$code"
