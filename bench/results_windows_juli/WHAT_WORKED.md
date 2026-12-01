# What worked: agent v0 on five levels (Juli, 2026-12-01, 14:55 to 15:42 CET)

Agent v0, quick profile, local stage, on a second machine and on the team's `sim-5` devices. This page lists
only what worked. Every statement comes from a run log or a file in this folder.

## Results

| Level | Devices | What worked | Minutes | Local runs |
|---|---|---|---|---|
| 1 Wash check | shaker, reader | **Completed with a `RESULT` line** | 5.3 | 5 |
| 3 Standard curve | shaker, reader | **Completed with a `RESULT` line** | 6.5 | 2 |
| 5 Manual read | reader | **Completed with a `RESULT` line** | 4.4 | 2 |
| 2 Spin down | shaker, Hettich, reader | The full centrifuge sequence ran on the first full attempt | 15 | 2 |
| 4 Lights out | arm, shaker, VSpin, reader | The robot arm moved a plate between 2 stations by teach points | 12 | 3 |

3 levels completed out of 3 that use only the shaker and the reader. The 2 levels with new devices drove those
devices correctly from `DEVICES.md` alone, with no extra device knowledge and no prebuilt steps.

## The agent generalizes without new instructions

- The same prompt and the same command produced all 5 workflows. Only the level number changed.
- Level 3 has about 10 times the logic of level 1 (plate map, 2 reads, blank subtraction, line fit, CV, flags).
  The agent got it right in 2 local runs. The numbers were recomputed by hand from the simulated reader's
  values and match: r2 0.999997, 30 samples, flags 12 `cv`, 6 `above`, 12 without a flag.
- Level 5 has 5 operator pauses with typed forms. All 5 were asked and used. The branch "the lid is still on"
  ran: the workflow asked the operator to remove the lid before it went on.
- The 3 completed workflows passed `uv run scripts/check.py`: `check_device()` before each connection, device
  names from `DEVICE_SET`, a `RESULT` line, no `simulate=True` default.

## New devices, first contact

**Hettich centrifuge (level 2).** On its first full run the generated workflow did, in order: mix 120 s at
800 rpm, ask for the 2 weights (92.4 g and 91.5 g, inside the 2 g rule), position the rotor at slot 1 and open
the door, load, position at slot 2, load the counterweight, close, spin at 1,000 × g with 120 s at speed, wait
for standstill, position and open for slot 1, unload, position and open for slot 2, unload. 10 device steps
completed. The steps are in `20261201T141513Z_v0_L2_local/2_workflow/shared/src/shared/steps/hettich/`.

**Robot arm (level 4).** The agent looked up the teach points on the platform, prepared the arm, and moved
plate P1 from `IN_1` to the shaker in 50 s. The shake then ran. The steps are in
`20261201T143019Z_v0_L4_local/2_workflow/shared/src/shared/steps/pf400/` (76 lines), with a plate history
helper in `shared/utils/plate_history.py`. This is working arm code for levels 4, 6, 7 and 8.

## The agent corrects itself and respects the rules

- Level 4: the first arm move failed with "expected float, got int". The agent fixed the parameter types, and
  the next run moved the plate.
- Every level: the first local run failed on a path problem of this machine. The agent found the cause each
  time and went on, without help.
- Level 1, earlier run: the agent found that it could not look up the reader without a change to the
  protected `shared/devices.py`. It stopped and reported it. It did not edit the protected file.
- In every final message the agent said what it had run and what it had not. It never claimed a deploy or a
  platform run.

## Safety that the protocols do not ask for

- The shaker clamp is released in a `finally` block, so a failed shake still frees the plate.
- The reader carrier is extended before each plate hand-over and retracted before each read. Every completed
  run ended with the carrier retracted and the plate with the operator.
- Operator prompts name the plate, the source, and the target ("Move the mixed assay plate from BioShake
  3000-T elm - Sim 5 to the extended carrier of Infinite 200 Pro - Sim 5 ...").
- Readings are paired by well name from the device reply, and the read step checks that all 96 wells came back
  exactly once.

## It runs on a second machine and a second operating system

The agent was built on macOS. The same script and prompt completed levels 1, 3 and 5 on Windows 10, from a
fresh clone, with a different person and a different OpenAI key. The first complete run took 5.3 minutes, in
the range of the runs on the first machine (3.5 to 6.0 minutes).

## Cost

| Level | Input tokens (cached) | Output tokens |
|---|---|---|
| 1 | 1.51 M (1.46 M) | 4.3 k |
| 3 | 1.08 M (1.03 M) | 5.6 k |
| 5 | 1.52 M (1.45 M) | 6.5 k |

About 96 % of the input was cached. A level costs 4 to 7 thousand output tokens.

## Reuse

- `shared/steps/` from these 5 attempts have code for 5 of the 6 devices. The steps for the BioShake, the
  reader, the Hettich, and the PF400 ran on the devices. The VSpin steps are written. They are candidates for
  the tested steps of agent v2.
- The 3 completed workflows are candidates for a deploy as `Level 1`, `Level 3`, and `Level 5`. Each attempt has
  the code at its repo path and a `changes.patch` against the agent's sandbox base.

Run logs and the other files of the completed levels are in this folder (see `README.md`).
