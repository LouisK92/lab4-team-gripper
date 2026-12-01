#!/usr/bin/env bash
# Run a workflow locally against the devices of DEVICE_SET and keep the full log.
#
#   tools/run_local.sh <workflow-dir> [workflow args...]
#   tools/run_local.sh w90-mix-test --duration 5 --no-read
#   tools/run_local.sh --profile fast w90-mix-test         # waits via scaled() take 10 % (test-profiles.toml)
#
# The log goes to runs/local/<workflow>__<YYYY-MM-DD_HHMMSS>__<who>.log (committed, see runs/README.md)
# and to the terminal. <who> = RUNNER_NAME (environment, else .env), else your git user.name.
# Operator prompts: LOCAL_OPERATOR=ask (terminal) or auto (scripted, like the scored run). See below.
# The script exits with the workflow's exit code, so callers (and agents) can tell pass from fail.
set -euo pipefail

repo="$(cd "$(dirname "$0")/.." && pwd)"

# Optional: --profile <name> from test-profiles.toml [workflow.<name>] (default: real, or $TEST_PROFILE).
profile="${TEST_PROFILE:-real}"
if [[ "${1:-}" == "--profile" ]]; then profile="$2"; shift 2; fi
eval "$(python3 -I - "$repo/test-profiles.toml" "$profile" <<'PY'
import sys, tomllib
p = tomllib.load(open(sys.argv[1], "rb"))["workflow"].get(sys.argv[2])
if p is None:
    sys.exit(f"echo 'unknown workflow profile {sys.argv[2]!r} in test-profiles.toml' >&2; exit 2")
print(f"export TEST_PROFILE={sys.argv[2]} TEST_TIME_SCALE={p['time_scale']} TEST_MIN_SECONDS={p['min_seconds']}")
PY
)"

if [[ $# -lt 1 ]]; then
  echo "usage: $0 [--profile real|fast|instant] <workflow-dir> [workflow args...]" >&2
  exit 2
fi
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
  echo "# profile: $TEST_PROFILE (time_scale $TEST_TIME_SCALE)"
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

# Device lock: all runs of one device set share the same simulated devices. Agents may think and code in
# parallel, but only one local run per device set touches the devices at a time; the others wait here.
device_set="$(grep -E '^DEVICE_SET=' "$repo/.env" | cut -d= -f2-)"
lock="/tmp/lab4-devices-${device_set:-unknown}.lock"
echo "# device lock: $lock (waiting if another run holds it)" | tee -a "$log"

set +e
python3 -I -c '
import fcntl, subprocess, sys, time
f = open(sys.argv[1], "a")
t0 = time.time()
fcntl.flock(f, fcntl.LOCK_EX)
if time.time() - t0 > 1:
    print(f"# waited {time.time() - t0:.0f} s for the devices", flush=True)
sys.exit(subprocess.call(sys.argv[2:]))
' "$lock" uv run --env-file "$repo/.env" --directory "$repo/$wf" workflow "$@" 2>&1 | tee -a "$log"
code=${PIPESTATUS[0]}
set -e

echo "# exit code: $code" >>"$log"
echo "log: $log (exit code $code)"
exit "$code"
