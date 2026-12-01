# Bench: how good is an agent version?

**Start here: [EVALUATION.md](EVALUATION.md)** (folder layout, where to look, the current checks, open metric questions).

Each `agent/run_agent.sh` call is one **attempt**, in its own folder:
`bench/results/<UTC time>_<version>_L<level>_<stage>/`. The folder name is the attempt's ID. The level's
workflow name stays the same in every attempt (`w11-level-1`, display name `Level 1`); the attempts differ by
folder. Nothing an attempt writes lands in the repo root.

```
<attempt>/
  meta.json        agent version, model, effort, profile, repo commit, start/end, exit code ("invalid" if it does not count)
  1_input/         INPUT      protocol.md (the protocol it got), prompt.md (the exact instruction)
  2_workflow/      OUTPUT 1   the generated workflow: every file the agent wrote, at its repo path
                              (w11-level-1/src/..., shared/src/shared/steps/..., PLAN.md), + changes.patch
  3_run/           OUTPUT 2   the local run logs of the workflow; the LAST log is the final run, earlier = failed tries
  4_eval/          OUR VERDICT  check.json (checker), trace.txt (decisions in order), metrics.json (time, tokens, runs)
  5_agent/         PROCESS    final_message.md (what the agent claims), usage.json (tokens per request),
                              transcript.jsonl + codex_events.jsonl (full conversation, local only)
  _sandbox/ _codex_home/      local only
```

To judge an attempt you look at **2_workflow** and **3_run**, with **4_eval** as our automatic summary of both.
**1_input** is what it got, **5_agent** is how it got there (efficiency, mistakes).

## Where to look: did the attempt do well?

1. `4_eval/check.json`, `4_eval/trace.txt`: the quick verdict, what the run did
2. `2_workflow/`: the code (parameters, steps the protocol leaves out, safe states, prompt texts), `PLAN.md` (v1+)
3. `3_run/*.log`: full detail of the run
4. `5_agent/final_message.md`: what the agent claims; compare with 1 to 3
5. `4_eval/metrics.json`, `5_agent/usage.json`: time, tokens, local runs

## Compare attempts

```bash
uv run bench/summarize.py --level 1        # writes 4_eval/ per attempt, and bench/RESULTS.md
diff bench/results/<A>/4_eval/trace.txt bench/results/<B>/4_eval/trace.txt   # did they decide the same?
diff -r bench/results/<A>/2_workflow bench/results/<B>/2_workflow           # did they write the same?
```

Checkers live in `bench/checks/level_<N>.py` (our reading of the protocol, not the official scoring).

## Promote an attempt

The repo root only holds the attempt we choose to deploy for a level (`w11-level-1/` etc.). Promote by applying
its patch: `git apply bench/results/<A>/2_workflow/changes.patch` (then `uv sync --directory w11-level-1`).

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
