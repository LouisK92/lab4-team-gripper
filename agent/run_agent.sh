#!/usr/bin/env bash
# Run one agent version on one protocol, in an isolated sandbox, and keep everything it did.
#
#   agent/run_agent.sh --version v0 --level 1                 # stage "local" (default): write + local run, no deploy
#   agent/run_agent.sh --version v0 --level 1 --stage full    # also deploy and run on the platform
#   agent/run_agent.sh --version v0 --level 1 --profile quick # settings from test-profiles.toml [agent.quick]
#   agent/run_agent.sh --version v0 --protocol my-request.md --display-name "Level 8" --workflow-dir w08-unseen
#
# Isolation:
#   - The sandbox is a fresh clone of the PUBLISHED event repo (tag event-v1): none of our level workflows,
#     notes, or research, unless the version's overlay/ adds them on purpose.
#   - Plus tools/ (shared by all versions) and agent/versions/<v>/overlay/ (the version's "system").
#   - Codex gets its own CODEX_HOME per run: no personal ~/.codex config or instructions leak in.
#
# Output: bench/results/<UTC timestamp>_<version>_<label>_<stage>/ (layout: bench/README.md)
#   meta.json, 1_input/ (protocol, prompt), 2_workflow/ (the code the agent wrote), 3_run/ (run logs),
#   4_eval/ (bench/summarize.py), 5_agent/ (final message, usage, transcript), _sandbox/ _codex_home/ (local)
#
# Runs share the team's simulated devices: run ONE at a time.
set -euo pipefail

# Everything runs inside main(): bash reads the whole function first, so editing this file during a run is safe.
main() {

repo="$(cd "$(dirname "$0")/.." && pwd)"
version="" level="" protocol="" display_name="" workflow_dir="" profile="default"
stage="" model="" effort="" timeout_min="" workflow_profile=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --version) version="$2"; shift 2 ;;
    --level) level="$2"; shift 2 ;;
    --protocol) protocol="$2"; shift 2 ;;
    --display-name) display_name="$2"; shift 2 ;;
    --workflow-dir) workflow_dir="$2"; shift 2 ;;
    --stage) stage="$2"; shift 2 ;;
    --model) model="$2"; shift 2 ;;
    --effort) effort="$2"; shift 2 ;;
    --profile) profile="$2"; shift 2 ;;
    --timeout-min) timeout_min="$2"; shift 2 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done

# Settings: test-profiles.toml [agent.default] < [agent.<profile>] < command-line flags.
eval "$(python3 -I - "$repo/test-profiles.toml" "$profile" <<'PY'
import sys, tomllib, shlex
agent = tomllib.load(open(sys.argv[1], "rb"))["agent"]
if sys.argv[2] not in agent:
    sys.exit(f"echo 'unknown agent profile {sys.argv[2]!r}' >&2; exit 2")
p = {**agent["default"], **agent[sys.argv[2]]}
for key, var in [("stage", "stage"), ("model", "model"), ("reasoning_effort", "effort"),
                 ("timeout_min", "timeout_min"), ("workflow_profile", "workflow_profile")]:
    print(f'[[ -n "${{{var}}}" ]] || {var}={shlex.quote(str(p[key]))}')
PY
)"

vdir="$repo/agent/versions/$version"
[[ -n "$version" && -f "$vdir/prompt.md" ]] || { echo "need --version with agent/versions/<v>/prompt.md" >&2; exit 2; }
command -v codex >/dev/null || { echo "codex CLI not installed (brew install codex)" >&2; exit 2; }

if [[ -n "$level" ]]; then
  protocol_rel="$(cd "$repo" && ls challenges/level-"$level"-*.md | head -1)"
  display_name="${display_name:-Level $level}"
  workflow_dir="${workflow_dir:-w1${level}-level-${level}}"   # w11..w18: no clash with w01-hello-world
  label="L$level"
elif [[ -n "$protocol" ]]; then
  protocol_rel="request/$(basename "$protocol")"
  [[ -n "$display_name" && -n "$workflow_dir" ]] || { echo "--protocol needs --display-name and --workflow-dir" >&2; exit 2; }
  label="$(basename "$protocol" .md)"
else
  echo "need --level or --protocol" >&2; exit 2
fi

run_id="$(date -u +%Y%m%dT%H%M%SZ)_${version}_${label}_${stage}"
out="$repo/bench/results/$run_id"
# Attempt layout (bench/README.md): 1_input 2_workflow 3_run 4_eval 5_agent, plus local-only _sandbox _codex_home
d_in="$out/1_input" d_wf="$out/2_workflow" d_run="$out/3_run" d_agent="$out/5_agent"
sandbox="$out/_sandbox"
mkdir -p "$d_in" "$d_wf" "$d_run" "$out/4_eval" "$d_agent"

# --- sandbox: published repo + tools + version overlay + .env -------------------------------------------------
git clone --quiet --branch event-v1 "$repo" "$sandbox" 2>/dev/null
# Infrastructure every version gets (not "knowledge"): local run logging and the local operator mode.
cp -R "$repo/tools" "$sandbox/tools"
cp "$repo/shared/src/shared/utils/operator_input.py" "$sandbox/shared/src/shared/utils/operator_input.py"
cp "$repo/shared/src/shared/utils/test_profile.py" "$sandbox/shared/src/shared/utils/test_profile.py"
cp "$repo/test-profiles.toml" "$sandbox/test-profiles.toml"
git -C "$sandbox" add -A && git -C "$sandbox" -c user.name=bench -c user.email=bench@local commit -qm "sandbox base"
[[ -d "$vdir/overlay" ]] && cp -R "$vdir/overlay/." "$sandbox/"
# includes.txt: repo files this version gives the agent ("<repo path> <sandbox path>" per line)
if [[ -f "$vdir/includes.txt" ]]; then
  while read -r src dst; do
    mkdir -p "$sandbox/$(dirname "$dst")" && cp -R "$repo/$src" "$sandbox/$dst"
  done < <(grep -vE '^[[:space:]]*(#|$)' "$vdir/includes.txt")
fi
# codex.conf: extra `codex exec -c key=value` settings of this version
conf_args=()
if [[ -f "$vdir/codex.conf" ]]; then
  while read -r line; do conf_args+=(-c "$line"); done < <(grep -vE '^[[:space:]]*(#|$)' "$vdir/codex.conf")
fi
[[ -n "$protocol" ]] && { mkdir -p "$sandbox/request"; cp "$protocol" "$sandbox/$protocol_rel"; }
cp "$repo/.env" "$sandbox/.env"
cp "$sandbox/$protocol_rel" "$d_in/protocol.md"

# --- prompt ------------------------------------------------------------------------------------------------
if [[ "$stage" == "full" ]]; then
  stage_steps="5. Deploy: \`uv run scripts/deploy.py $workflow_dir\`.
6. Run it on the platform: \`uv run scripts/run.py start $workflow_dir --follow\`. When it waits for an operator
   (exit code 3), act as the operator: \`uv run scripts/run.py resume <run-id> --data '{...}' --follow\`, with
   realistic test values for the fields. Repeat until the run is COMPLETED. Every platform run counts: find
   mistakes locally first."
else
  stage_steps="Do NOT deploy and do NOT start platform runs. Stop after step 4."
fi
python3 -I - "$vdir/prompt.md" "$d_in/prompt.md" "$protocol_rel" "$workflow_dir" "$display_name" "$stage_steps" <<'EOF'
import sys
src, dst, proto, wf, name, steps = sys.argv[1:]
text = open(src).read()
for key, val in {"PROTOCOL_PATH": proto, "WORKFLOW_DIR": wf, "DISPLAY_NAME": name, "STAGE_STEPS": steps}.items():
    text = text.replace("{{" + key + "}}", val)
open(dst, "w").write(text)
EOF

# --- codex, isolated ---------------------------------------------------------------------------------------
export CODEX_HOME="$out/_codex_home"
mkdir -p "$CODEX_HOME"
openai_key="$(grep -E '^OPENAI_API_KEY=' "$repo/.env" | cut -d= -f2-)"
[[ -n "$openai_key" ]] || { echo "OPENAI_API_KEY is empty in .env" >&2; exit 2; }
printf '%s' "$openai_key" | codex login --with-api-key >/dev/null

started="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
model_args=()
[[ -n "$model" ]] && model_args=(-m "$model")

set +e
# The protocol's operator-input field names, so the local auto-operator behaves like the scored one.
operator_fields="$(python3 -I - "$sandbox/$protocol_rel" <<'PY'
import re, sys
text = open(sys.argv[1]).read()
m = re.search(r"^## Operator inputs\s*$(.*?)(?=^## )", text, re.S | re.M)
print(",".join(re.findall(r"^\|\s*`([A-Za-z_][A-Za-z0-9_]*)`", m.group(1), re.M)) if m else "")
PY
)"
echo "operator fields: ${operator_fields:-none}" >"$d_agent/operator_fields.txt"
effort_args=()
[[ -n "$effort" ]] && effort_args=(-c "model_reasoning_effort=\"$effort\"")
mkdir -p "$sandbox/.prefect"   # the sandbox cannot write ~/.prefect (cost v0 one failed local run)
(cd "$sandbox" && LOCAL_OPERATOR_FIELDS="$operator_fields" TEST_PROFILE="$workflow_profile" PREFECT_HOME="$sandbox/.prefect" RUNNER_NAME="agent-$version" UV_CACHE_DIR="$sandbox/.uv-cache" timeout "$((timeout_min * 60))" codex exec \
  --skip-git-repo-check \
  --sandbox workspace-write \
  -c sandbox_workspace_write.network_access=true \
  --json \
  --output-last-message "$d_agent/final_message.md" \
  ${model_args[@]+"${model_args[@]}"} \
  ${effort_args[@]+"${effort_args[@]}"} \
  ${conf_args[@]+"${conf_args[@]}"} \
  - <"$d_in/prompt.md" >"$d_agent/codex_events.jsonl" 2>"$d_agent/codex_stderr.log")
code=$?

# --- review + fix (versions with review_prompt.md): a fresh read-only reviewer session checks the workflow
#     against docs/agent/SAFETY.md; on "VERDICT: FIX" its findings go back to the SAME agent session once.
verdict="none"
if [[ -f "$vdir/review_prompt.md" && $code -eq 0 ]]; then
  thread_id="$(head -1 "$d_agent/codex_events.jsonl" | python3 -I -c 'import json,sys; print(json.load(sys.stdin).get("thread_id",""))')"
  python3 -I - "$vdir/review_prompt.md" "$d_agent/review_prompt.md" "$protocol_rel" "$workflow_dir" <<'PY'
import sys
src, dst, proto, wf = sys.argv[1:]
open(dst, "w").write(open(src).read().replace("{{PROTOCOL_PATH}}", proto).replace("{{WORKFLOW_DIR}}", wf))
PY
  (cd "$sandbox" && timeout 900 codex exec --skip-git-repo-check --sandbox read-only --json \
    --output-last-message "$d_agent/review.md" \
    ${model_args[@]+"${model_args[@]}"} ${effort_args[@]+"${effort_args[@]}"} ${conf_args[@]+"${conf_args[@]}"} \
    - <"$d_agent/review_prompt.md" >"$d_agent/review_events.jsonl" 2>>"$d_agent/codex_stderr.log")
  verdict="$(grep -oE 'VERDICT: (PASS|FIX)' "$d_agent/review.md" 2>/dev/null | tail -1 | cut -d' ' -f2)"
  verdict="${verdict:-unknown}"
  if [[ "$verdict" == "FIX" && -n "$thread_id" && -f "$vdir/fix_prompt.md" ]]; then
    python3 -I - "$vdir/fix_prompt.md" "$d_agent/fix_prompt.md" "$d_agent/review.md" "$workflow_dir" <<'PY'
import sys
src, dst, review, wf = sys.argv[1:]
open(dst, "w").write(open(src).read().replace("{{REVIEW}}", open(review).read()).replace("{{WORKFLOW_DIR}}", wf))
PY
    (cd "$sandbox" && LOCAL_OPERATOR_FIELDS="$operator_fields" TEST_PROFILE="$workflow_profile" PREFECT_HOME="$sandbox/.prefect" \
      RUNNER_NAME="agent-$version" UV_CACHE_DIR="$sandbox/.uv-cache" timeout "$((timeout_min * 60))" codex exec resume \
      --skip-git-repo-check -c 'sandbox_mode="workspace-write"' -c sandbox_workspace_write.network_access=true --json \
      --output-last-message "$d_agent/final_message.md" \
      ${model_args[@]+"${model_args[@]}"} ${conf_args[@]+"${conf_args[@]}"} \
      "$thread_id" - <"$d_agent/fix_prompt.md" >"$d_agent/fix_events.jsonl" 2>>"$d_agent/codex_stderr.log")
    code=$?
  fi
fi
set -e
ended="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

# --- collect -----------------------------------------------------------------------------------------------
# All sessions (agent, reviewer, fix) count: one transcript each, one merged usage.json.
n=0
while read -r session; do
  n=$((n + 1))
  cp "$session" "$d_agent/transcript_$n.jsonl"
  (cd "$repo" && uv run scripts/codex_usage.py "$session" --level "${level:-0}" --owner "team-gripper" \
     --timed-run-id "none" --out "$d_agent/usage_$n.json" >/dev/null) || echo "usage $n failed" >&2
done < <(find "$CODEX_HOME/sessions" -name 'rollout-*.jsonl' 2>/dev/null | sort)
[[ -f "$d_agent/transcript_1.jsonl" && $n -eq 1 ]] && mv "$d_agent/transcript_1.jsonl" "$d_agent/transcript.jsonl"
python3 -I - "$d_agent" <<'PY'
import json, sys, pathlib
d = pathlib.Path(sys.argv[1]); parts = sorted(d.glob("usage_*.json"))
if parts:
    merged = json.loads(parts[0].read_text())
    merged["requests"] = sorted((r for p in parts for r in json.loads(p.read_text())["requests"]), key=lambda r: r["at"])
    merged["sessions"] = len(parts)
    (d / "usage.json").write_text(json.dumps(merged, indent=2) + "\n")
    for p in parts: p.unlink()
PY
# Everything the agent changed or added, relative to the sandbox base (workflow, shared/steps, ...):
git -C "$sandbox" add -A && git -C "$sandbox" diff --cached --binary HEAD -- . ':(exclude).prefect' ':(exclude).uv-cache' \
  ':(exclude)**/.venv' ':(exclude)runs' ':(exclude)**/uv.lock' ':(exclude)**/__pycache__' >"$d_wf/changes.patch"
git -C "$sandbox" diff --cached --stat HEAD -- . ':(exclude).prefect' ':(exclude).uv-cache' ':(exclude)**/.venv' \
  ':(exclude)runs' >"$d_wf/changes_stat.txt"
# 2_workflow/: every file the agent wrote or changed, at its repo path (workflow src, shared/steps, PLAN.md, ...)
git -C "$sandbox" diff --cached --name-only HEAD -- . ':(exclude).prefect' ':(exclude).uv-cache' ':(exclude)**/.venv' \
  ':(exclude)runs' ':(exclude)**/uv.lock' ':(exclude)**/__pycache__' ':(exclude)SUBMISSION.md' | while read -r f; do
  if [[ -f "$sandbox/$f" ]]; then mkdir -p "$d_wf/$(dirname "$f")" && cp "$sandbox/$f" "$d_wf/$f"; fi
done
if [[ -d "$sandbox/runs/local" ]]; then cp "$sandbox"/runs/local/*.log "$d_run/" 2>/dev/null || true; fi
rm -rf "$CODEX_HOME/auth.json"   # never keep the key in results

cat >"$out/meta.json" <<EOF
{
  "run_id": "$run_id",
  "version": "$version",
  "level": "${level:-null}",
  "protocol": "$protocol_rel",
  "stage": "$stage",
  "model": "${model:-codex default}",
  "reasoning_effort": "${effort:-codex default}",
  "profile": "$profile",
  "workflow_profile": "$workflow_profile",
  "repo_commit": "$(git -C "$repo" rev-parse --short HEAD)$(git -C "$repo" diff --quiet || echo '-dirty')",
  "started": "$started",
  "ended": "$ended",
  "codex_exit_code": $code,
  "review_verdict": "$verdict"
}
EOF
echo "done: $out (codex exit $code)"
}

main "$@"; exit $?
