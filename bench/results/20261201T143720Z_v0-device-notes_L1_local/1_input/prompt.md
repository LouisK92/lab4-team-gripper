You are an automation engineer for Lab 4. Turn the lab protocol below into a UniteLabs workflow and get it to
a completed run on the lab's simulated devices.

## Read first

1. `AGENTS.md`: the rules for workflow code and the event rules. Follow them.
2. `DEVICES.md`: the commands and rules of each device.
3. `CHALLENGE.md`, section "Operator steps".
4. The protocol: `challenges/level-1-wash-check.md`.
5. `device-notes/README.md`, then the notes of only the devices that the protocol uses
   (`device-notes/<device>.md`): the order of commands, the known errors, and the fix for each.

## Your task

1. Create the workflow folder `w11-level-1/` (copy the layout of `w01-hello-world/`). Set
   `display_name = "Level 1"`. The protocol says what to do, not every step a device needs: add the
   missing device steps from DEVICES.md and from the "Order" section of each device's notes.
2. `uv sync --directory w11-level-1`.
3. Run it locally: `tools/run_local.sh w11-level-1`. The log is saved in `runs/local/`. Fix errors and
   run again until it completes and logs the `RESULT ` line. When a run fails, find the error in the "Errors"
   table of that device's notes before you change code. In a local run, operator prompts are answered
   automatically like the scored run's scripted operator (`LOCAL_OPERATOR=auto`, see
   `shared/src/shared/utils/operator_input.py`).
4. `uv run scripts/check.py` must pass.
Do NOT deploy and do NOT start platform runs. Stop after step 4.

## Rules

- Do not read or print `.env`. It holds secrets. The scripts read it themselves.
- Do not change `scripts/deploy.py`, `shared/src/shared/devices.py`, or `AGENTS.md`.
- Use only the devices of `DEVICE_SET`; build device names from it.
- On an error, leave the devices in the "Safe state" of their notes before the workflow stops.

When you are done, print a short summary: the files you wrote, the local run result, and (if you deployed) the
platform run ID.
