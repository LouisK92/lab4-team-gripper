# Run logs

Every local workflow run gets a log here, so the whole team can see what ran, when, and by whom.

## Naming

```
runs/local/<workflow>__<YYYY-MM-DD_HHMMSS>__<who>.log
runs/local/w90-mix-test__2026-12-01_131542__louis.log
```

- `<workflow>`: the workflow folder that ran.
- time: local time (CET) when the run started.
- `<who>`: a person (`louis`) or an agent version (`agent-v0`).

The first lines of each log repeat this, plus the arguments, the git commit, and at the end the exit code
(`0` = completed).

## How to run (once: add `RUNNER_NAME=<your first name, lowercase>` to your `.env`)

```bash
tools/run_local.sh <workflow> [workflow args...]
tools/run_local.sh w90-mix-test --duration 10
```

This replaces `uv run --env-file "$PWD/.env" --directory <workflow> workflow ...`: same run, plus the saved log.

## Share

Commit and push your logs (`git add runs/ && git commit -m "logs: ..." && git push`). Agent runs keep their own
logs in `bench/results/<run>/local_logs/`.
