# Bench: how good is an agent version?

Each `agent/run_agent.sh` call is one **attempt**, in its own folder:
`bench/results/<UTC time>_<version>_L<level>_<stage>/`. The folder name is the attempt's ID. The level's
workflow name stays the same in every attempt (`w11-level-1`, display name `Level 1`); the attempts differ by
folder. Nothing an attempt writes lands in the repo root.

| File | What | In git |
|---|---|---|
| `meta.json` | version, level, stage, model, effort, profile, repo commit, start/end, exit code | yes |
| `prompt.md` | the exact prompt the agent got | yes |
| `final_message.md` | the agent's own summary | yes |
| `changes.patch`, `changes_stat.txt` | everything the agent wrote or changed (workflow + shared/steps), no uv.lock | yes |
| `local_logs/` | its local run logs | yes |
| `usage.json` | token use per request | yes |
| `trace.txt` | the decisions: phases, steps, operator prompts/answers, errors, RESULT (by `summarize.py`) | yes |
| `check.json` | our checker for the level (by `summarize.py`) | yes |
| `transcript.jsonl`, `codex_events.jsonl` | the full agent conversation (about 600 KB) | no, local only |
| `code/` | every file the agent wrote, at its repo path: the workflow `src/`, `shared/steps/`, `PLAN.md` | yes |
| `workflow/`, `sandbox/`, `codex_home/` | full copies | no, local only |

## Where to look: did the attempt do well?

1. `check.json`: which of our checks pass
2. `trace.txt`: what the run did (phases, steps, operator prompts and answers, RESULT)
3. `local_logs/*.log`: full detail; the last log is the final run, earlier ones are the failed tries
4. `code/`: how it does it (parameters, safe-state handling, prompt texts)
5. `code/<workflow>/PLAN.md` (v1+): what it intended, the open choices it made
6. `final_message.md`: what the agent claims; compare with 1 to 3
7. `meta.json`, `usage.json`: time, tokens, settings
8. `transcript.jsonl` (local only): how it got there

`meta.json` has `"invalid": "<reason>"` for attempts that do not count (harness bugs).

## Compare attempts

```bash
uv run bench/summarize.py --level 1        # writes trace.txt + check.json per attempt, and bench/RESULTS.md
diff bench/results/<A>/trace.txt bench/results/<B>/trace.txt     # did they decide the same?
diff bench/results/<A>/changes.patch bench/results/<B>/changes.patch
```

Checkers live in `bench/checks/level_<N>.py` (our reading of the protocol, not the official scoring).

## Promote an attempt

The repo root only holds the attempt we choose to deploy for a level (`w11-level-1/` etc.). Promote by applying
its patch: `git apply bench/results/<A>/changes.patch` (then `uv sync --directory w11-level-1`).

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

See [RESULTS.md](RESULTS.md) (generated).
