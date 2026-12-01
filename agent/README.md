# Agent (team-gripper)

Turns a lab protocol written for people into a UniteLabs workflow (`wNN-*/` Python package), runs it, and
gets it to a completed run on our simulated devices (`sim-5`).

## Why this lives inside the repo

The submission zip must contain "your agent: its code, prompts, and instructions" (JUDGING.md, Handovers), and a
timed run uses "a fresh clone of the published repository plus your system". So the agent is part of the repo.
Isolation comes from the sandbox, not from the folder: each agent run happens in a fresh clone of the published
repo (tag `event-v1`) that contains only what the version gives it.

## Input and output

- **Input:** the protocol (`challenges/level-N-*.md`, or a plain-text request for level 8 / our own protocols),
  plus the version's prompt and system files.
- **Output:** a workflow folder `wNN-*/` with display name `Level N`, a local run log with a `RESULT ` line,
  and in stage `full` a deployed workflow and a completed platform run.

## Engine

The [Codex CLI](https://github.com/openai/codex) (`codex exec`, non-interactive) with the event OpenAI key.
Why: the organizers recommend it, it is a full coding agent (reads files, edits, runs shell commands), it reads
`AGENTS.md` itself, and `scripts/codex_usage.py` turns its session log into the required `usage.json`.
Alternatives if we outgrow it: our own loop on the OpenAI Responses API (LiteLLM would only replace the API
client; we would still build the tool loop) with `scripts/usage_log.py`.

## Layout

```
agent/
├── README.md
├── run_agent.sh            # one version × one protocol → isolated sandbox → bench/results/<run>/
└── versions/
    └── v0/
        ├── prompt.md       # the task prompt (template: {{PROTOCOL_PATH}}, {{WORKFLOW_DIR}}, ...)
        └── overlay/        # optional: files copied into the sandbox (our "system": rules, shared/steps, checkers)
tools/run_local.sh          # local run with a saved log (runs/local/), used by humans and by the agent
bench/                      # results and metrics, see bench/README.md
```

A new version = copy `versions/vN` to `versions/vN+1`, change one thing, run the bench, compare.

## Versions

| Version | Change | Status |
|---|---|---|
| v0 | Baseline: published repo + a plain task prompt. No extra knowledge, no shared steps, no checks. | L1 local: completed in 3.5 min, 2 local runs |
| v2 | v1 + test every protocol branch with fixed operator answers, iterate with the fast profile. | built |
| v1 | + `docs/agent/PLAYBOOK.md`, + `docs/agent/SAFETY.md` (safety knowledge base, 42-item checklist) and `docs/device-research/` in the sandbox, + plan-first prompt, + full AGENTS.md (Codex cut it at 32 KiB), + **review step**: a fresh read-only reviewer session checks the workflow against SAFETY.md + no-hard-coding; on `VERDICT: FIX` its findings go back to the same agent session once. | built, not run |
| v2 (idea) | + tested `shared/steps/` per device from the best v0/v1 attempts | |

## Version files

`prompt.md` (required), `overlay/` (files copied into the sandbox), `includes.txt` (repo files copied into the sandbox), `codex.conf` (extra `-c` settings), `review_prompt.md` + `fix_prompt.md` (review step).

## Run

Prerequisites: `brew install codex`; `OPENAI_API_KEY` in `.env` (the `sk-...` secret).

```bash
agent/run_agent.sh --version v0 --level 1                 # write + local run only (no platform runs)
agent/run_agent.sh --version v0 --level 1 --profile quick # low reasoning effort, fast waits (test-profiles.toml)
agent/run_agent.sh --version v0 --level 1 --stage full    # also deploy + platform run (overwrites our "Level 1")
agent/run_agent.sh --version v0 --protocol path/to/request.md --display-name "Level 8" --workflow-dir w08-unseen
```

Run one at a time: all runs share the team's simulated devices.

## Known caveats

- Stage `full` deploys `[team-gripper] Level N` and replaces whatever is deployed. The 16:15 snapshot scores
  what is deployed then.
- Operator pauses in a LOCAL run: not yet tested how a local run waits for and receives operator input
  (see ../../open-questions.md). Level 1 has one (barcode).
- The sandbox gets a copy of `.env` (the scripts need it). The prompt tells the agent not to read it. Check
  transcripts for secrets before committing them.
- `codex exec` flags were written for Codex 0.172; verify on the first run.
