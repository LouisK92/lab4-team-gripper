# Bench: how good is an agent version?

Each `agent/run_agent.sh` call writes one folder `bench/results/<UTC time>_<version>_<label>_<stage>/`:

| File | What |
|---|---|
| `meta.json` | version, level, stage, model, repo commit, start/end, codex exit code |
| `prompt.md` | the exact prompt the agent got |
| `transcript.jsonl` | the Codex session log (also the timed-run transcript format) |
| `codex_events.jsonl`, `codex_stderr.log` | the raw `codex exec --json` output |
| `usage.json` | token use per request (`scripts/codex_usage.py`) |
| `final_message.md` | the agent's final summary |
| `workflow/` | the code the agent wrote |
| `local_logs/` | the local run logs (`tools/run_local.sh`) |
| `sandbox/`, `codex_home/` | gitignored |

## Metrics (per run)

1. **Completed:** the last local run (or platform run, stage `full`) completed and logged a valid `RESULT` line.
2. **Correct:** the RESULT matches the protocol, recomputed from the run's data; the steps the protocol leaves
   out are there (clamp, carrier, ...); operator inputs are used. (Checker: to build, per level.)
3. **Iterations:** local runs and platform runs until the first completed run.
4. **Time:** start to end.
5. **Tokens:** from `usage.json`.
6. **Rules:** `scripts/check.py` passes; only our device set; `check_device()` called.

## Metrics (per version, over N repeats of the same protocol)

- Pass rate (completed and correct), e.g. 5/5.
- Spread: mean and worst iterations, time, tokens.
- Consistency of the code: do repeats produce the same device-command sequence?

## Results

| Run | Version | Level | Stage | Completed | Correct | Iterations | Time | Tokens | Notes |
|---|---|---|---|---|---|---|---|---|---|
