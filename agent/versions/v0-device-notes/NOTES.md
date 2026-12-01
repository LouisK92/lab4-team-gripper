# Agent variant: v0 plus device notes

Written 2026-12-01. Not run yet.

This folder is separate from `v1` (playbook and plan-first prompt). It was first written as `v1`, before the
team's `v1` was on `main`, and renamed so that it replaces nothing. The device notes do not depend on the prompt
here: `overlay/device-notes/` can be copied into another version's overlay as it is.

## The one change from v0

`overlay/device-notes/`: one short file per device with the commands, the order of operations, the known errors,
and the fix for each. The prompt has 3 added lines that point to them. Everything else is v0.

The notes were written once, outside a timed run, from 3 sources:

- `DEVICES.md` (the simulated connectors),
- the UniteLabs docs device pages, read through the docs MCP server (BioShake, Tecan Infinite 200, PreciseFlex
  400; the docs have no page for the Hettich, the VSpin, or the Liconic),
- `docs/device-research/` (vendor manuals).

No model request at run time is needed for them, so they add no requests and no waiting to a timed run. They do
add input tokens: the agent reads the README and the files of its devices.

## Run

```bash
agent/run_agent.sh --version v0-device-notes --level 2
```

## Not tested

- No agent run has used this variant. Compare it with v0 and v1 on the same level before you rely on it.
- The notes repeat `DEVICES.md` where a rule costs a run. If `DEVICES.md` changes, update the notes.
- The error names marked [U] come from docs pages for newer connector versions. The simulated connectors may
  word them differently.
- One finding from the docs: the BioShake docs page uses other command names (`shake_controller.
  start_shaking_with_runtime`, `elm_controller.lock_elm`) than the simulated connector
  (`shaker_controller.start_for_time`, `clamp_controller.secure`). An agent that copies from the docs fails.

## Open points of the runner (found on 2026-12-01, not part of this variant)

- Codex loads only the first 32,768 bytes of `AGENTS.md` (41,650 bytes) as project instructions; the events log
  of every run starts with that error. Set `project_doc_max_bytes` in the run's Codex config.
- The docs MCP server is not registered in the run's Codex config. v0 reached it with hand-written `curl` calls
  (4 of 14 commands in the first recorded run).
- On Windows the runner needs Python 3.11+ as `python3`, `rsync`, and LF output from Python, and the Codex
  sandbox (`--sandbox workspace-write`) rejected every command. Not solved.
