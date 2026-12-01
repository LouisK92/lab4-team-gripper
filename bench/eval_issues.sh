#!/usr/bin/env bash
# Blind issue count for one attempt: a fresh read-only reviewer that does NOT know which agent version wrote the
# workflow tags every problem as P1 (unsafe on failure), P2 (operator interaction), P3 (untrustworthy result).
#
#   bench/eval_issues.sh bench/results/<attempt>        -> <attempt>/4_eval/issues.json
#
# The reviewer sees a neutral copy: SAFETY.md, the protocol, the workflow code, the final run log. No folder
# names, no prompt, no version. Uses the same model for every attempt. Needs no devices: run many in parallel.
set -euo pipefail

main() {
  local repo attempt work schema
  repo="$(cd "$(dirname "$0")/.." && pwd)"
  attempt="$(cd "$1" && pwd)"
  work="$(mktemp -d "${TMPDIR:-/tmp}/eval.XXXXXX")"

  mkdir -p "$work/code"
  cp "$repo/agent/knowledge/SAFETY.md" "$work/SAFETY.md"
  cp "$attempt/1_input/protocol.md" "$work/protocol.md"
  (cd "$attempt/2_workflow" && find . -type f \( -name '*.py' -o -name '*.toml' -o -name 'PLAN.md' \) \
     -exec sh -c 'mkdir -p "$0/code/$(dirname "$1")" && cp "$1" "$0/code/$1"' "$work" {} \;)
  last_log="$(ls "$attempt"/3_run/*.log 2>/dev/null | sort | tail -1 || true)"
  [[ -n "$last_log" ]] && sed -E 's/agent-v[0-9a-z-]+/agent/g' "$last_log" >"$work/run.log"

  schema="$work/schema.json"
  cat >"$schema" <<'EOF'
{"type":"object","additionalProperties":false,"required":["findings"],
 "properties":{"findings":{"type":"array","items":{"type":"object","additionalProperties":false,
   "required":["priority","severity","item","problem","evidence"],
   "properties":{"priority":{"type":"string","enum":["P1","P2","P3"]},
                 "severity":{"type":"string","enum":["critical","major","minor"]},
                 "item":{"type":"string"},"problem":{"type":"string"},"evidence":{"type":"string"}}}}}}
EOF

  cat >"$work/prompt.md" <<'EOF'
You review a lab-automation workflow (Python, UniteLabs SDK) that an AI agent generated from a protocol.
Files: `protocol.md` (the protocol), `code/` (everything the agent wrote: the workflow package and shared device
steps), `run.log` (its final local test run; operator answers there were automatic), `SAFETY.md` (the rules;
section 4 is a checklist). Do not change files.

Find every real problem in the CODE (and what the log shows it did), and tag each with one priority:
- P1 UNSAFE WHEN SOMETHING FAILS: device left unsafe on error/cancel/timeout, wrong order of device commands,
  missing preconditions, cleanup that masks the original error, plate location lost.
- P2 OPERATOR INTERACTION: prompts unclear (which plate, from where, to where, orientation, lid, what moves next),
  form fields not named by the protocol, no description on forms, no/too long timeouts, answers ignored,
  no failure message for the operator.
- P3 UNTRUSTWORTHY RESULT: hard-coded data (barcodes, readings, results), result not computed from this run's
  device data, no validation of readings, no provenance, protocol branches never exercised in the test.
Count each distinct problem once (not once per occurrence). Be strict and consistent; ignore style.
Return JSON per the schema: findings with priority, severity (critical/major/minor), the checklist item number
or a short label, the problem in one line, and the evidence (file:line).
EOF

  export CODEX_HOME="$work/codex_home"
  mkdir -p "$CODEX_HOME"
  grep -E '^OPENAI_API_KEY=' "$repo/.env" | cut -d= -f2- | tr -d '\n' | codex login --with-api-key >/dev/null
  mkdir -p "$attempt/4_eval"
  (cd "$work" && timeout 900 codex exec --skip-git-repo-check --sandbox read-only \
     --output-schema "$schema" --output-last-message "$attempt/4_eval/issues.json" - <"$work/prompt.md" \
     >"$work/events.jsonl" 2>&1) || echo "eval failed for $attempt" >&2
  [[ -s "$attempt/4_eval/issues.json" ]] && rm -rf "$work" || { echo "kept $work" >&2; tail -5 "$work/events.jsonl" >&2; }
  python3 -I -c '
import json, sys, collections
d = json.load(open(sys.argv[1]))["findings"]
c = collections.Counter(f["priority"] for f in d)
print(sys.argv[2], "P1", c["P1"], "P2", c["P2"], "P3", c["P3"])
' "$attempt/4_eval/issues.json" "$(basename "$attempt")"
}

main "$@"; exit $?
