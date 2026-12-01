#!/usr/bin/env bash
# Run a workflow locally against the devices of DEVICE_SET and keep the full log.
#
#   tools/run_local.sh <workflow-dir> [workflow args...]
#   tools/run_local.sh w90-mix-test --duration 5 --no-read
#
# The log goes to runs/local/<workflow>__<YYYY-MM-DD_HHMMSS>__<who>.log (committed, see runs/README.md)
# and to the terminal. <who> = RUNNER_NAME (environment, else .env), else your git user.name.
# Operator prompts: LOCAL_OPERATOR=ask (terminal) or auto (scripted, like the scored run). See below.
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
who="${RUNNER_NAME:-$(grep -E '^RUNNER_NAME=' "$repo/.env" 2>/dev/null | cut -d= -f2- || true)}"
who="${who:-$(git -C "$repo" config user.name || true)}"
who="$(printf '%s' "${who:-unknown}" | tr '[:upper:]' '[:lower:]' | tr -c 'a-z0-9-' '-' | sed 's/-*$//')"
log="$log_dir/${wf}__$(date +%Y-%m-%d_%H%M%S)__${who}.log"

{
  echo "# workflow: $wf"
  echo "# args: $*"
  echo "# who: $who"
  echo "# started: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "# git: $(git -C "$repo" rev-parse --short HEAD 2>/dev/null || echo none)$(git -C "$repo" diff --quiet 2>/dev/null || echo ' (dirty)')"
} >"$log"

# Operator prompts in local runs (shared/utils/operator_input.py): "ask" in a terminal, "auto" otherwise.
# Override: LOCAL_OPERATOR=auto tools/run_local.sh ...   Fixed answers: LOCAL_OPERATOR_ANSWERS='{"barcode": "P001"}'
if [[ -z "${LOCAL_OPERATOR:-}" ]]; then
  if [[ -t 0 ]]; then LOCAL_OPERATOR=ask; else LOCAL_OPERATOR=auto; fi
fi
export LOCAL_OPERATOR
echo "# operator: $LOCAL_OPERATOR ${LOCAL_OPERATOR_ANSWERS:-}" >>"$log"

set +e
uv run --env-file "$repo/.env" --directory "$repo/$wf" workflow "$@" 2>&1 | tee -a "$log"
code=${PIPESTATUS[0]}
set -e

echo "# exit code: $code" >>"$log"
echo "log: $log (exit code $code)"
exit "$code"
