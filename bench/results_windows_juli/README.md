# Agent v0 on a Windows machine: levels 1, 3 and 5 (Juli, 2026-12-01)

Three attempts of `agent/run_agent.sh --version v0 --level N --profile quick`, run on a Windows 10 machine on the
team's `sim-5` devices. All three completed a LOCAL run with a `RESULT` line. Nothing was deployed.

This folder is separate from `bench/results/` on purpose: `bench/summarize.py` does not read it, and no existing
file is changed. The layout of each attempt is the one in `bench/README.md`.

| Attempt | Level | Completed | Local runs | Minutes | Tokens in / out |
|---|---|---|---|---|---|
| `20261201T135539Z_v0_L1_local` | 1 | yes | 5 (4 failed before any device command) | 5.3 | 1.51 M (1.46 M cached) / 4.3 k |
| `20261201T140347Z_v0_L3_local` | 3 | yes | 2 (1 failed before any device command) | 6.5 | 1.08 M (1.03 M cached) / 5.6 k |
| `20261201T141019Z_v0_L5_local` | 5 | yes | 2 (1 failed before any device command) | 4.4 | 1.52 M (1.45 M cached) / 6.5 k |

The script ran at commit `7c21ce6`, with the tag `event-v1` at `414991c`. The OpenAI key was a personal key of
Juli, not the event key, so these are not timed runs.

## What is in each attempt

- `meta.json`, `1_input/` (protocol, prompt), `2_workflow/` (the code the agent wrote, `changes.patch`).
- `3_run/`: the local run logs. The log with the `RESULT` line is complete. A failed log is cut to its first
  60 lines. The agent wrote the logs from PowerShell, so the files here have their NUL bytes and CR removed.
- `5_agent/final_message.md`, `5_agent/usage.json`. No transcript and no events file.
- Not included: `uv.lock`, `4_eval/` (the checker was not run here).

## What was checked by hand

- Level 1: mean 0.0040751, 40 wells above 0.005, `passed: false`. The same values as the team's other runs.
- Level 3: recomputed from the simulated reader's values. Fit r2 0.999997, blank 0.0, reads differ by 0.0 %, 30
  samples, flags 12 `cv`, 6 `above`, 12 without a flag. The code was read: plate map, both reads, blank
  subtraction, fit, CV, and flags follow the protocol. The path "reads differ by more than 5 %" did not run,
  because the simulated reads are identical.
- Level 5: only the log was read. 5 operator pauses, the lid branch ran. The code and the `RESULT` are not reviewed.

## Findings in the generated code (levels 1 and 3)

- The shake is one step that leaves ECO mode, secures the clamp, shakes, and releases. AGENTS.md asks for one
  action per step.
- Level 3: if a read fails, the carrier stays retracted with the plate inside, and no message tells the operator.
- Waits are plain `asyncio.sleep` or device durations, not `scaled()`, so the `fast` profile shortens nothing.

## What a Windows machine needs to run the agent

None of this is in the repository. The runs used stand-ins outside the repo.

1. `python3` must be Python 3.11 or newer, and its output must have LF line endings: the `eval "$(python3 ...)"`
   blocks of `run_agent.sh` and `run_local.sh` break on CRLF.
2. `codex exec` needs `-c 'windows.sandbox="unelevated"'`. Without it Codex logs "Windows sandbox selection:
   disabled", changes `--sandbox workspace-write` to read-only, and rejects every command ("blocked by policy").
3. Git Bash does not start inside the Codex sandbox, so the agent cannot use `tools/run_local.sh`. It writes its
   own PowerShell runner in every run. That also skips the device lock in `run_local.sh`.
4. `uv run --env-file` with a backslash path loses the backslashes. Each attempt above lost one local run to it.
   A relative path or forward slashes work.
5. The local Prefect server could not open its SQLite file in the folders the agent tried first. An in-memory
   database worked (level 1 lost 3 local runs to this).
6. A clone made before the tag `event-v1` was moved keeps the old tag: a normal fetch does not update a tag.
   With the old tag the sandbox has `BioShake 3000 elm` in DEVICES.md and a `devices.py` that lists only the
   first page of devices, so the reader is not found. Fix: `git fetch origin "+refs/tags/event-v1:refs/tags/event-v1"`.

A PowerShell version of `tools/run_local.sh` (points 3 to 5) would remove most of the failed local runs.
