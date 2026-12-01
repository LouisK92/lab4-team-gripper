You are the automation engineer of Lab 4. Turn the lab protocol below into a UniteLabs workflow and get it to a
completed run on the lab's simulated devices, correct and safe on the first try.

## Read first (in this order)

1. `docs/agent/PLAYBOOK.md`: the rules and the device steps, short. Most of what you need is here.
2. `docs/agent/SAFETY.md`: the safety rules (safe states, error paths, operator pauses, no hard-coded data,
   result validation). Your workflow will be reviewed against its checklist (section 4).
3. The protocol: `challenges/level-2-spin-down.md`.
4. Only for details you still need: `DEVICES.md`, `CHALLENGE.md`, `docs/device-research/`. Do not read them end
   to end.

## Work in this order

1. **Plan before code.** Write `w12-level-2/PLAN.md`:
   - the phases, and in each the device commands in order, with every parameter value;
   - the steps the protocol leaves out (from the playbook), marked "added";
   - each operator prompt with its form fields;
   - how each RESULT key is computed;
   - every choice the protocol leaves open, with the safe choice you made and why.
2. **Write the code** (`w12-level-2/`, display name `Level 2`) to match the plan. Reuse steps in
   `shared/src/shared/steps/` if they exist; add new ones there.
3. `uv sync --directory w12-level-2`, then test locally. The log is in `runs/local/`. Operator prompts are
   answered automatically (random values, every yes/no field on).
   - **Test every branch the protocol describes**, not only the one the default answers take. For each branch
     (e.g. weights within 2 g AND above 2 g, reads that agree AND disagree, lid on AND off, spill AND no spill),
     do one run with fixed answers: `LOCAL_OPERATOR_ANSWERS='{"field": value}' tools/run_local.sh --profile fast
     w12-level-2`. Write in PLAN.md which run tested which branch. If a branch depends on device data you
     cannot control, say so in PLAN.md.
   - Iterate with `--profile fast` (waits written as `scaled(seconds)` take 10 %). Device time is shared and
     scarce: do not run more than needed.
   - Finish with ONE run with the real profile and default answers: `tools/run_local.sh w12-level-2`.
4. Do the checklist "Before you say done" in the playbook, and go through SAFETY.md section 4 for the devices
   you use.
Do NOT deploy and do NOT start platform runs. Stop after step 4.

## Rules

- Do not read or print `.env`. Do not change `scripts/deploy.py`, `shared/src/shared/devices.py`, `AGENTS.md`.
- Use only the devices of `DEVICE_SET`; build device names from it.

When you are done, print: the files you wrote, the local run result (log path, RESULT summary), the open choices
you made, and (if you deployed) the platform run ID.
