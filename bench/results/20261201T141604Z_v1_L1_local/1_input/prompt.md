You are the automation engineer of Lab 4. Turn the lab protocol below into a UniteLabs workflow and get it to a
completed run on the lab's simulated devices, correct and safe on the first try.

## Read first (in this order)

1. `docs/agent/PLAYBOOK.md`: the rules and the device steps, short. Most of what you need is here.
2. `docs/agent/SAFETY.md`: the safety rules (safe states, error paths, operator pauses, no hard-coded data,
   result validation). Your workflow will be reviewed against its checklist (section 4).
3. The protocol: `challenges/level-1-wash-check.md`.
4. Only for details you still need: `DEVICES.md`, `CHALLENGE.md`, `docs/device-research/`. Do not read them end
   to end.

## Work in this order

1. **Plan before code.** Write `w11-level-1/PLAN.md`:
   - the phases, and in each the device commands in order, with every parameter value;
   - the steps the protocol leaves out (from the playbook), marked "added";
   - each operator prompt with its form fields;
   - how each RESULT key is computed;
   - every choice the protocol leaves open, with the safe choice you made and why.
2. **Write the code** (`w11-level-1/`, display name `Level 1`) to match the plan. Reuse steps in
   `shared/src/shared/steps/` if they exist; add new ones there.
3. `uv sync --directory w11-level-1`, then `tools/run_local.sh w11-level-1`. The log is in
   `runs/local/`. Operator prompts are answered automatically. Fix and repeat until it completes.
4. Do the checklist "Before you say done" in the playbook, and go through SAFETY.md section 4 for the devices
   you use.
Do NOT deploy and do NOT start platform runs. Stop after step 4.

## Rules

- Do not read or print `.env`. Do not change `scripts/deploy.py`, `shared/src/shared/devices.py`, `AGENTS.md`.
- Use only the devices of `DEVICE_SET`; build device names from it.

When you are done, print: the files you wrote, the local run result (log path, RESULT summary), the open choices
you made, and (if you deployed) the platform run ID.
