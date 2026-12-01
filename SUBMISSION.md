# Submission: team-gripper

Device set: sim-5

## Levels

We did not deploy level workflows for the benchmark. Our focus was the system around the agent and its
evaluation (see "Your own challenge"). Every agent attempt, with the workflow it wrote and its local run logs on
sim-5, is in `bench/results/` (levels 1, 2, 3, 5).

| Level | Workflow slug | ID of a completed run |
|---|---|---|
| 1 | | |
| 2 | | |
| 3 | | |
| 4 | | |
| 5 | | |
| 6 | | |
| 7 | | |
| 8 | | |

## Timed runs

| Level | Platform run ID | Started (UTC) | Files |
|---|---|---|---|

None (local runs only, see `bench/results/<attempt>/5_agent/usage.json` for the token use of every attempt).

## Your agent

- Where its code and instructions are in this repository: `agent/` (README, `run_agent.sh`, versions `v0`,
  `v1-safety`, `v1`, `v2`), the safety knowledge base `agent/knowledge/SAFETY.md`, shared tooling in `tools/`,
  `shared/src/shared/utils/operator_input.py` (local operator mode), `shared/src/shared/utils/test_profile.py`.
- The model and the tool or framework it runs in: Codex CLI 0.172 (`codex exec`), default model `gpt-6.2-sol`,
  with the event OpenAI key; a second, read-only Codex session acts as the safety reviewer.
- How to start it: `agent/run_agent.sh --version v1 --level 1` (local stage) or `--stage full` (deploy and
  platform run). See `agent/README.md`.

## Your own challenge (optional)

**"A workflow that completes is not a workflow you can trust."** We built and measured the system around a
protocol-to-workflow agent:

1. Isolated, recorded agent attempts (`agent/run_agent.sh` → `bench/results/<attempt>/`: input, generated
   workflow, run logs, evaluation, agent process). Device lock for parallel attempts on one device set.
2. A local test operator that behaves like the scored one (random values, only protocol fields, fails on hidden
   required fields).
3. A safety knowledge base (`agent/knowledge/SAFETY.md`: safe states, error paths, operator pauses, no hard-coded
   data, result validation; 42-item checklist) and a review step: an independent reviewer agent checks every
   generated workflow and sends its findings back to the author agent.
4. Measurement: a blind issue evaluator (`bench/eval_issues.sh`), a reproducibility extractor (`bench/repro.py`),
   cost metrics (`bench/summarize.py`), pitch tables (`bench/pitch_tables.py` → `pitch/data/`).
   Evaluation guide: `bench/EVALUATION.md`. Review that motivated it: `bench/reviews/`.

## Notes for the judges (optional)

- The level 8 request was not visible to us by 15:45, so we did not run level 8.
- `shared/src/shared/utils/operator_input.py` has a local-only operator mode (env `LOCAL_OPERATOR`); deployed
  runs never set it and pause on the platform as before.
