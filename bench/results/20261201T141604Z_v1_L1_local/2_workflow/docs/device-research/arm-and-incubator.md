# Robot arm (PF400 on rail) and incubator (Liconic STX110-HCBT): real-device research

Purpose: what a workflow must know so that it is safe on the REAL devices, and where the real devices differ
from the simulation in [DEVICES.md](../../DEVICES.md). Numbers carry a source tag `[n]` (see "Sources").
`UNCERTAIN` marks a value that I could not confirm in a primary source, or that I inferred.

---

## 1. Brooks PreciseFlex 400 (PF400), extended reach, 750 mm Z, on a 1 m rail

### 1.1 Specifications (Brooks user manual 615287 Rev C, Appendix B [1])

| Item | Value |
|---|---|
| Payload | 0.5 kg including the servo gripper [1]. (1.2 kg standard version without gripper.) |
| Horizontal reach | 579 mm standard, **734 mm extended** (with servo gripper) [1] |
| Z stroke | 400, **750**, or 1160 mm [1] |
| Joint ranges | J2 shoulder ±93°, J3 elbow ±168°, J4 wrist ±960° (with servo gripper) [1] |
| Repeatability | ±0.090 mm arm; ±0.05 mm linear rail [1] |
| Speed | typical TCP speed 500 mm/s; max acceleration 2000 mm/s² [1]; rail up to 750 mm/s [1] |
| Rail lengths | 1.0, 1.5, 2.0 m [1] |
| Manual-mode speed limit | 250 mm/s (teach/jog mode) [1] |
| Encoders | arm axes: absolute encoders [1]; gripper: incremental encoder, must be homed [1] |
| Brakes | only the Z axis has a fail-safe brake; shoulder, elbow, wrist have **no** brakes [1] |
| Stop distance | servos decelerate at ~0.12 g (1250 mm/s²): ~100 mm / 0.4 s from 500 mm/s [1] |
| Interfaces | Ethernet TCP/IP (TCP Command Server "TCS", port 10100 typical), EtherNet/IP, web UI [1][7] |
| Environment | 0–40 °C ambient, 10–75 % RH non-condensing [1] |

### 1.2 Servo gripper (23 N spring gripper) [1]

- A spring closes the fingers. **If power is lost the gripper closes and keeps holding** (spring only:
  ~6 N at the portrait grip, ~8 N at the landscape grip, 9–10 N fully open) [1]. Brooks rates the spring force
  as "adequate to prevent dropping titer plates weighing up to 200 g" [1].
- Motor + spring: max closing force ~24–26 N; max opening force ~8–12 N [1].
- Reference grips in the manual: **portrait ~83 mm, landscape ~123 mm** (SBS footprint 127.76 × 85.48 mm) [1].
  The simulation's 124.0 mm close / 133.0 mm open is a landscape grip, consistent with this.
- An **end-of-travel sensor** reads "fully closed" (TCS `IsFullyClosed`, true within ~2 mm of closed) [1][4].
  At power-up: not fully closed means a plate is still in the gripper [1].
- **Homing opens the gripper to its full hard stop** [1][4]. Brooks: "the operator should be directed to remove
  the plate before homing the robot" [1]. Homing with a plate in the jaws drops the plate.
- On a power-off or E-stop the servo closes the gripper slowly over a 500 ms delay [1].
- In free mode the servo counterbalances the spring, so the fingers can be moved by hand [1]. Freeing the
  gripper axis while a plate is held can release it. Integrators free all axes except the gripper [6].

TCS gripper commands (TCS Plate-handling / SSGrip module [2][4][5][6]):

| Command | Meaning |
|---|---|
| `GraspPlate <width_mm> <speed_%> <force_N>` | Close to slightly narrower than `width` under a force cap. Reply `-1` = something held, `0` = closed on nothing [4][5]. Positive force grips by closing, negative by opening (inside grip) [4]. |
| `ReleasePlate <width_mm> <speed_%>` | Open to `width`, lift the force cap [4][5]. |
| `IsFullyClosed` | End-of-travel sensor [4]. |
| `GraspData <width> <speed> <force>` | Grasp used by the controller's own `PickPlate` [4]. |

Typical values used by open-source drivers: force **10 N** (AD-SDL [5], PyLabRobot default [4], Galago [6],
and the UniteLabs teach-point grasp); finger speed 50 % (PyLabRobot [4]), 100 % (AD-SDL [5]), 10 % (Galago [6]).

### 1.3 Plate-presence checks via the gripper

1. Use the `GraspPlate` reply (-1/0) when the driver exposes it [4][5].
2. Read the gripper joint after the grab: with a plate, the jaws stop at the plate (~124 mm). With nothing, they
   run past the target to the narrower set point [4]. AD-SDL accepts a release when the jaws are within 5 mm of
   target [5]; a 2 mm tolerance around the expected width is stricter and safer.
3. `IsFullyClosed` = true means the gripper is empty [1][4].
4. Check **after the lift-off** from the nest too: a plate that stuck in the nest is "held" at the grab and lost
   on the lift.

### 1.4 Safety / collaborative behaviour

- The PF400 is TÜV-verified as a collaborative SCARA. The manual says it "can only apply approximately
  20–60 N" [1]. Brooks' example risk assessment gives a max free-space collision force of 80 N, a max trapping
  force (downward Z at 50 mm/s) of 80 N, and max forces under manual control of 60 N [1].
- The Brooks example workcell uses an **approach point 50 mm above the instrument and a final motion into the
  instrument at 50 mm/s** (10 % of 500 mm/s) [1].
- Collision detection is servo-error based. A blocked axis trips one of these errors [3][4]:
  - `-3100` hard envelope error (position error too large): motor power is disabled.
  - `-3122` soft envelope error.
  - `-3101` PID output saturated > 200 ms (collision or over-drive).
  - `-3105` motor stalled (for example, closing the gripper by position onto something rigid [4]).
  PyLabRobot treats all four as "collision" and notes that high power drops [4].
- Safety zones (configurable) stop motion and cut power if the TCP enters or leaves a zone [1].
- Soft E-stop: rapid stop, power stays on (`-1045`). Hard E-stop: power off, Z brake engages (`-1028`) [1][3].
  After a hard E-stop the shoulder, elbow, and wrist can be pushed by hand. The Z brake-release button lets the
  Z axis fall under gravity [1].
- "Hand-safe" does not mean "safe to have people in the cell overnight". Brooks still recommends a risk
  assessment and safety glasses [1].

### 1.5 Power-up, attach, home, free mode (TCS) [4][5][6]

Sequence: `hp 1 <timeout>` (high power on) → `attach 1` (take control) → `home` if not homed (DataID 2800) →
set profiles → move. `sysState` 21 = "GPL project attached to robot" (ready) [5].

- `-1046` power not enabled, `-1009` no robot attached, `-1021` robot not homed [3].
- With an axis outside its soft limit (for example after it was pushed in free mode) every move is refused with
  `-1012` until the axis is driven back [4].
- `freemode <axis>` / `freemode -1` (end). Free mode requires attachment (TCS 3.0) [2][4].
- `halt` stops the current motion and leaves power on [4].
- Firmware `MoveToSafe` / `movetosafe` closes the gripper **by position, without force sensing** [4]. Do not use
  it with a plate in the gripper. Use taught SAFE joints instead.

### 1.6 Motion profiles [4][5]

A TCS profile has: `Speed` %, `Speed2` % (Cartesian), `Accel` %, `Decel` %, `AccRamp` s, `DecRamp` s,
`InRange` (-1 = blend through, 0 = no settle check, >0 = settle tolerance), and `Straight` (straight-line vs
joint-interpolated).

Examples from AD-SDL [5]:

| Profile | Speed | Accel/decel | Straight |
|---|---|---|---|
| slow | 30 % | 50 % | no |
| fast | 120 | 100 % | no |
| straight | 70 % | 50 % | yes |

- Straight-line moves are needed for the vertical APPROACH↔NEST segment.
- A straight-line move cannot change Righty/Lefty configuration (`-1042`) [3].
- Near full extension a straight-line move can fail with `-1040` a few degrees before full reach [3].
- A large Z component in a straight-line move can trip a soft envelope error unless the Z speed check
  (TCS ≥ 3.0C2) is on [2].

### 1.7 Error codes relevant to workflows [3][5]

| Code | Text | What to do |
|---|---|---|
| -1009 | No robot attached | attach, retry once |
| -1012 | Joint out-of-range (past soft limit) | target outside the limits: a planning bug, do not retry |
| -1021 | Robot not homed | home **only if the gripper is empty** |
| -1028 | Hard E-Stop | stop the run, operator |
| -1039 | Position too close (inside the inner unreachable circle or at a singularity) | a planning bug, do not retry |
| -1040 | Position too far (beyond reach) | a planning bug, do not retry |
| -1042 | Can't change robot config | use joint moves or the same configuration |
| -1046 | Power not enabled | power on (`hp 1`), only after the cause is known |
| -1600 | Power off requested | stop the run |
| -3100 / -3101 / -3105 / -3122 | envelope / saturation / stall = **collision** | stop the run, do not auto-recover |
| -2800…-2823 | TCS parameter / command errors | a bug |

### 1.8 Recovery after a collision or a dropped plate

- PyLabRobot `recover_from_fault` re-enables power, re-attaches, and re-homes. It deliberately **does not move
  the arm**, and the caller must "confirm the obstacle is removed" first [4].
- With a plate still in the gripper, the home step drops the plate (see 1.2). Order: operator removes or
  secures the plate → power on → attach → home.
- Never auto-retry a motion after a collision error. The plate position is then unknown.
- Dropped plate (grab check fails, or the width after the lift is wrong): stop, mark the plate location
  `UNKNOWN`, park the arm at the nearest SAFE **without** passing through the nest area, and ask the operator.

### 1.9 Teach points and approach practice

- Path pattern: SAFE (folded) → TRANSITION (in front of the station, 120 mm higher) → APPROACH (25 mm above the
  nest) → NEST. This matches the UniteLabs teach points and the common practice (AD-SDL: approach 15 mm above,
  then a slow straight move [5]; Brooks example: 50 mm approach, 50 mm/s final motion [1]).
- Open the gripper **before** the descent to an empty nest. Lift slowly after the grab, so a stuck or
  misaligned plate shows up as a servo error instead of a flipped plate.
- AD-SDL places by moving to 2 mm above the nest, then to the nest, then releasing [5].
- Optional compliance (`EnableCompliance`) and Z height detection (`HeightDetect`) need extra controller
  licences [5]. Do not assume them.
- When a joint move holds a plate, keep the gripper joint at the grip width. Galago overrides the gripper value
  of every joint target while a plate is held [6]. A taught pose that has `gripper` = open would release the
  plate.

### 1.10 Rail integration

- The rail is an extra axis in the same kinematic chain (configured through DataID 16050) [1]. Arm and rail can
  move in one interpolated motion.
- Safe practice (my recommendation): move the rail only with the arm **folded at a SAFE pose**, so a held plate
  never sweeps past other stations. Do not combine a long rail travel with an arm extension.
- Rail max 750 mm/s, repeatability ±0.05 mm [1].

---

## 2. Liconic STX110-HCBT automated incubator

### 2.1 What "HCBT" means (Liconic catalogue [8][9][10])

- **HC = "Humid Cooler"**: +4…+25 °C, max ~90 % RH (STX110 flyer, 2024 [8]). The 2009 StoreX manual says
  4–20 °C, 90–95 % RH [11].
- **BT = "Bench-Top"**: the robotic gate and transfer station are low on the unit, transfer height
  **200 ± 10 mm** above the table [8].
- The incubator variant is **IC**: 33…50 °C (70 °C with the HT option), max 95 % RH [8].
- CO2 is an **option** ("Fast CO2", "Additional CO2") [8], not standard on any climate type.
- UNCERTAIN / IMPORTANT: by the catalogue, a real STX110-HC **cannot hold 37 °C**. The simulation and the
  challenges say "the incubator holds 37 °C" and use a CO2 controller. The lab's unit is either configured
  differently from the catalogue, or the name is only a label. On a real run, **read the set and actual
  temperature (and CO2) and refuse to start if they are not at 37 °C / 5 %.** Do not trust the name.

### 2.2 Specifications [8][11]

| Item | Value |
|---|---|
| Capacity, 17 mm plates (MTP with lid) | **110** = 5 cassettes × 22 levels (23 mm pitch) [8][4] |
| Capacity, 22–24 mm plates | 85; 27 mm: 75; deep-well 44 mm: 50; 53 mm: 40 [8] |
| Max plate height in a 22-level cassette | ~17 mm including the lid (cassette pitch 23 mm) [4][8] |
| Temperature (HC) | 4…25 °C; (IC) 33…50 °C. Absolute maximum 50 °C, or 70 °C with HT: higher damages the drives [11] |
| Humidity sensor accuracy | ±1.5 % RH at 23 °C [11]; temperature resolution 0.1 °C (PT100) [11] |
| CO2 sensor | NDIR, warm-up 5 min to operate, **30 min to full accuracy** [11] |
| CO2 gas use (5 %, 37 °C) | <1 l/h standby; ~7 l/h with 2-min access cycles; ~18 l/h with 30-s cycles [11] |
| Width | 485 mm (flyer) [8] |
| Interface | RS-232, 9600 baud, even parity; PLC-style `ST/RS/RD/WR` commands [11][4][6] |

### 2.3 Transfer station, gate, handling time

- The transfer station is **outside** the climate chamber, at the robotic gate. A plate on the transfer
  station is at ambient conditions [11].
- The handler turns the shovel to the transfer station, then lifts and lowers to get or put the plate [11].
  The gate opens only for the transfer and closes when the handler is turned in [11].
- Plate sensors:
  - Transfer-station plate sensor `RD 1813` (optional on some units [8]; "all StoreX transfer stations are
    equipped" in the 2009 manual [11]).
  - Shovel sensor `RD 1812`.
  - 2nd transfer-station sensor `RD 1807` [11].
  - Real drivers check that after an unload `1813`=1 and `1812`=0, and after a load `1813`=0 and
    `1812`=0 [6].
- There is no per-slot occupancy sensor. Slot presence is learned while a plate is handled (shovel sensor),
  through the optional barcode reader (`ST 1910` positions the lift for BCR reading) [11][4], or from software
  inventory. UNCERTAIN: how the UniteLabs connector implements `check_plate_present(cassette, level)` on a
  real unit.
- Handling time per access:
  - StoreX manual: UHS (ultra-high-speed) handlers max ~12 s (STX40) and **~20 s (larger units)** per access.
    Standard handlers are about half as fast [11].
  - Liconic brochure: "loading times down to 6 seconds" [9]. STX40 datasheet: "high speed handling (20 s)" [12].
  - UNCERTAIN: expect **~10–40 s per load or unload** on an STX110, depending on the handler option. The
    simulation takes 0.5 s.
  - Drivers use 60 s (PyLabRobot [4]) to 90 s (Galago [6]) timeouts per command.
- Climate recovery:
  - Liconic says the small robotic gate gives the "fastest recovery times" and stable climate with frequent
    access [12][9].
  - The CO2 controller adds a fixed "gate access" dose per gate opening, and a larger "user access" dose after
    the glass door opens [11].
  - The brochure chart shows recovery over minutes, not seconds [9]. UNCERTAIN: no exact gate-recovery time is
    published. Plan for minutes.
  - After start-up, temperature and humidity can take **several hours** to settle (condensation is normal) [11].

### 2.4 Initialization and command protocol [11][4][6]

- Handshake `CR` → `CC`.
- **Activate / initialize handling: `ST 1801`.** It is used after a cold start or after a reset (`ST 1900`).
  Liconic: "should not be used as an on-off function" [11].
- Ready flag `RD 1915` (1 = ready). Wait ≥200 ms after any command before the first poll; poll every
  100–200 ms [11]. Only send a command when ready = 1 [11].
- Unload (slot → transfer station): `WR DM0 <cassette>`, `WR DM5 <level>`, `ST 1905`. Load: same with
  `ST 1904` [11][6].
- Pitch / cassette type is `DM23` and levels `DM25` [11][4]. Wrong values crash the shovel into a cassette.
- Plate-ready flag (`RD 1914` / `1815`) goes to 1 as soon as the plate is on the transfer station during an
  unload, before the handler has finished. An arm may start its pick on this flag to save time [11].
- Climate:
  - Set temperature `WR DM890` (0.1 °C units, 370 = 37.0 °C); actual temperature `RD DM982`.
  - Humidity `DM893` / `DM983`.
  - CO2 `WR DM894` (0.01 % units, 500 = 5.00 %); actual CO2 `RD DM984` [11][4].

### 2.5 Errors and states [11][4][6]

- When a handling action times out: `RD 1814` (error flag) = 1, the cause is in `RD DM200`, and the reset is
  `ST 1900` (then `ST 1801` again) [11].
- Key DM200 codes [11]:

  | Code | Meaning |
  |---|---|
  | 00001 | general handling timeout |
  | 00007 / 00008 | gate open / close error |
  | 00009 | lift positioning |
  | 00010 | user access + manual carousel rotation |
  | 00012 | undefined level requested |
  | **00013** | **export while a plate is on the transfer station** |
  | 00014 | lift init |
  | **00015** | **plate already on the shovel** |
  | **00016** | **no plate on the shovel** |
  | 00017 | no recovery possible |
  | 001xx | import (load) errors |
  | 002xx | export (unload) errors |

  Galago also maps 06163 to "Failed to load plate. There might be a plate at specified location" [6].
- Controller errors E0–E5: relay, command, program, hardware, write-protected, base unit [4].
- Alarms [11]: "No initialization", "Gate timeout", "Glass door timeout", "Water level low", "Access collision"
  (glass door opened while the shovel is out: risk of damage), "System busy access".
- **Remote access has priority over manual access.** The integrator must make sure that no remote command
  starts while a person is accessing the unit (check the ready bit) [11].
- The gate may move on its own (time-outs, external commands). Never let the arm or a hand into the gate
  opening [11].

### 2.6 Minimizing door/gate openings in kinetic incubations (practice)

- Each gate access costs CO2 and climate. Gas use goes up ~7× (2-min cycles) to ~18× (30-s cycles) over
  standby [11].
- For a kinetic read, unload just in time:
  1. Start `unload` so the plate reaches the transfer station when the arm and the reader are free.
  2. Pick on the plate-ready flag.
  3. Return the plate directly after the read.
- Never park a plate on the transfer station or on a bench nest between reads. It is outside the climate
  (see 2.3).
- A 96-well plate taken out of 37 °C cools at the edges first. Re-equilibration takes 15–30 min [13], and
  temperature gradients cause edge effects [14]. Keep the out-of-incubator time short and **the same for every
  read**, and log it.
- Do not open the user door during a run. A glass-door access also triggers an alarm and the user-access gas
  dose [11].
- One plate on the transfer station at a time. The single transfer station is the bottleneck. Schedule around
  it.

---

## 3. Workcell-level practice

### 3.1 Plate tracking

- Keep one record per plate, with exactly one location at any time:
  - nest / station names
  - `STX_C<c>_L<l>`
  - `STX_TRANSFER`
  - `ARM_GRIPPER` (in transit)
  - devices' inner positions
  - `UNKNOWN`

  Update it **after each confirmed step**: for the arm, after the grab and lift check; for the incubator,
  after its ready flag and sensor check. Log every move with a timestamp (the challenges' `history`).
- An action whose outcome is unknown (timeout, exception mid-move) sets the location to `UNKNOWN`, never the
  intended target.
- Before each pick: the source holds the plate (by your record; on the real STX also `RD 1813`/`1812`). Before
  each place: the target is empty by your record. The real devices refuse some conflicts (STX 00013/00015);
  the arm refuses none.

### 3.2 Safe states on error

| Situation | Safe action |
|---|---|
| Arm OK, plate in the gripper | Finish the place to a known free nest (its source, or a designated parking nest), then go to SAFE. Do not open the gripper anywhere else. |
| Arm faulted (collision codes, E-stop) | Do **not** home, power-cycle, or free the gripper. Leave the plate held (the spring keeps it). Stop the run and tell the operator exactly where the arm and the plate are. |
| Arm OK, gripper empty | Move to the nearest SAFE (fold), then to the SAFE of `IN_1` or a park point. |
| Incubator error (`1814`=1) | Read `DM200` and log it. Do not reset blindly: a reset re-initializes the handler with a plate possibly on the shovel (00015). Only reset if no plate is on the shovel. |
| Plate on the transfer station when the run aborts | Load it back into its slot if the incubator is healthy. Otherwise it is at ambient and must be in the operator message. |
| Any device | Leave doors closed, shakers stopped, and nothing in transit. Record the last known location of every plate in the result/log. |

### 3.3 Scheduling in parallel

- The arm is a single resource. Lock it per move sequence, from SAFE back to SAFE.
- Incubator unload/load (10–40 s real) can run while the arm serves another station, as long as nothing
  needs `STX_TRANSFER` in that time.
- Liconic short-access commands allow one queued access while another executes [11]. Do not rely on this
  through the connector.
- Avoid deadlock: at most one plate per nest, at most one plate on the transfer station. Do not pick up a plate
  without a reserved destination.

### 3.4 "Lights-out" (overnight) rules of thumb

Sources [1][11][15] plus common integrator practice.

- **Pre-flight:**
  - arm powered, attached, homed; gripper empty (`IsFullyClosed`)
  - incubator initialized, ready = 1, error flag 0
  - temperature and CO2 at set point (the CO2 sensor needs 30 min after power-up for full accuracy [11])
  - gas supply available
  - expected plates present, destination nests empty
- **Every command has a timeout.** Motions are never blindly retried. Only idempotent reads and status polls
  are retried.
- Conservative motion: reduced speed when a plate is held, slow straight-line final approach, rail moves only
  when folded.
- No people in the cell during unattended runs (collaborative ≠ zero risk) [1]. Remote access has priority
  over manual access at the STX [11].
- A complete log: every command, reply, error code, and plate move with a time, and climate readings during
  incubations.
- A failure leaves a stable state (3.2) and a clear message: which plate, which device, what the operator must
  do.

---

## 4. Real device vs simulation (DEVICES.md)

### PF400

| # | Simulation | Real device |
|---|---|---|
| 1 | `grab` always succeeds; the arm does not know where a plate is. | `GraspPlate` reports held/not held; the jaw width and `IsFullyClosed` show presence [1][4]. Check them. |
| 2 | "Call `home` before the first move of a run." | Home **opens the gripper fully** and drops a held plate [1][4]. Only home with an empty gripper. The arm axes have absolute encoders: home mostly re-references the gripper [1][4]. |
| 3 | Only reach / soft-limit faults (-1039, -1040, -1012). | Collisions give -3100/-3101/-3105/-3122 and drop power [3][4]. Other faults: -1021 not homed, -1046 power off, -1009 not attached, -1028 E-stop [3]. |
| 4 | Accepts every reachable pose, no obstacle model. | Hits whatever is in the way. Only the taught SAFE→TRANSITION→APPROACH→NEST paths are known to be free. |
| 5 | Profile slot n = 20 × n % speed. | Profiles are controller-stored sets (speed, accel, decel, ramps, InRange, straight) [4][5]. Slot contents must be read from the real controller. UNCERTAIN how the connector maps them. |
| 6 | `force` ≤ 15 N, jaw 73–133 mm. | 23 N gripper: spring alone ~6–10 N, motor + spring up to ~24–26 N [1]. Jaw range depends on fingers and calibration (PyLabRobot default 60–145 mm [4]). |
| 7 | No power, attach, E-stop, or free mode. | Needs power + attach; E-stop circuit; free mode; manual-mode limit 250 mm/s [1][4]. |
| 8 | Moves take time at the profile speed. | Plus acceleration ramps and settling; a stop from 500 mm/s takes ~100 mm [1]. |
| 9 | — | Payload 0.5 kg including the gripper [1]; spring rated for plates ≤ 200 g [1]. A full deep-well plate is near the limit. |

### Liconic STX110

| # | Simulation | Real device |
|---|---|---|
| 1 | Holds 37 °C, has a CO2 controller, no temperature command. | "HC" = Humid Cooler, 4–25 °C by catalogue [8]. CO2 is an option [8]. Temperature is settable (`DM890`) [11]. **Verify 37 °C / 5 % CO2 by reading the actual values before a run.** |
| 2 | Does not sense the arm at the transfer station; `sync_for()` needed. | A transfer-station sensor (`RD 1813`) and a shovel sensor (`RD 1812`) exist [11]. Unloading onto an occupied station gives error 00013 [11]. **Never call `sync_for()` on the real STX** (stx_sim.py says so). |
| 3 | `initialize` 0.4 s; `unload`/`load` ~0.5 s. | Handling ~10–40 s per access (UNCERTAIN, model dependent) [11][9][12]. Init takes "a few seconds" or more [11]. Use 60–90 s timeouts [4][6]. |
| 4 | CO2 reading follows a new target in ~30 s. | Recovery takes minutes. The CO2 sensor needs 30 min to full accuracy after power-up [11]. Climate settles over hours after start-up [11]. |
| 5 | Plate tokens start in C1_L1, C1_L2, C3_L5; `unload` of an empty slot raises `-25 Plate not detected`. | Real errors come as the error flag + `DM200` codes (00016 no plate on the shovel, 0002xx export errors) [11]. UNCERTAIN how the connector maps them to `BarcodeError` codes. |
| 6 | `check_plate_present(cassette, level)` per slot. | No per-slot sensor; slot presence comes from handling, the optional barcode reader, or inventory [11][8]. UNCERTAIN how the real connector answers. |
| 7 | — | Manual access (user/glass door) conflicts with remote commands. "Access collision" alarm; remote has priority [11]. |
| 8 | — | Max plate height in the 22-level cassette is ~17 mm including the lid [8][4]. Taller labware needs other cassettes. |

---

## 5. Recommended default parameters for workflows

### PF400 (in the simulation's terms; verify on the real controller)

| Parameter | Default | Why |
|---|---|---|
| Grip close width (SBS plate, landscape) | **124.0 mm** (taught NEST grasp) | Manual landscape grip ~123 mm [1]; UniteLabs teach point |
| Open width before an approach / after a release | **133.0 mm** | Taught grasp; inside the jaw range |
| Grip force | **10.0 N** (range 5–15 N) | Teach-point grasp; PyLabRobot / AD-SDL / Galago default [4][5][6]; spring alone ~6–8 N [1] |
| Grip / release finger speed | **50.0 %** | PyLabRobot default [4] |
| Lidded plate | same width, grip the **plate body below the lid skirt** (taught NEST Z) | Gripping the lid only lifts the lid. UNCERTAIN: depends on the taught Z and the plate type |
| Plate-held check | after the grab and after the lift: jaw width within **±2 mm of 124.0 mm**, and not fully closed | [1][4][5] |
| APPROACH ↔ NEST (vertical, plate or not) | slowest profile: sim slot **1** (20 %), straight line | Brooks example: final motion at 50 mm/s = 10 % [1] |
| TRANSITION ↔ APPROACH | sim slot 1–2 (20–40 %) | near the devices |
| SAFE ↔ TRANSITION, with a plate | sim slot **2** (40 %), max 3 (60 %) | holding force ~10 N; liquid in open wells |
| Transit, empty gripper | sim slot 3–4 (60–80 %) | never slot 5 (100 %) on a first real run |
| Profile slots ≤ 0 | never | 0 % or undefined speed in the sim mapping |
| Rail moves | only at SAFE (arm folded), not combined with an extension | collision risk while sweeping |
| Approach offset | 25 mm (taught APPROACH); do not shorten | Brooks example uses 50 mm [1] |
| `home` | once at the start, **only if the gripper is empty** | home opens the gripper [1] |
| Move timeout | ~3 × (distance / speed) + 10 s | catch hung moves |
| Retries | 0 for moves; ≤ 1 for attach / power after a known cause | position unknown after a failure |

### Liconic STX110

| Parameter | Default | Why |
|---|---|---|
| `initialize` | once per connector restart, before any plate command; check that ready = 1 first | [11]; DEVICES.md |
| CO2 target | 5.0 % (as the protocols ask) | standard for cell work; ELISA itself needs no CO2 |
| Temperature (real) | read the set and actual value (`DM890` / `DM982`); require 37.0 ± 0.5 °C before plates go in | HC catalogue range 4–25 °C [8] |
| Command timeout, load/unload | **90 s** (60 s minimum) | real handling 10–40 s [11]; drivers use 60–90 s [4][6] |
| Initialize timeout | 60 s | UNCERTAIN; "a few seconds" in the manual [11] |
| Ready polling (real) | first poll ≥ 200 ms after a command, then every 100–200 ms | [11] |
| Plates on the transfer station | max 1; pick right after `unload`; `load` right after the place | ambient outside the gate [11] |
| Time on the transfer station or bench between reads | as short as possible and **the same each cycle**; log it | plate cooling and edge effects [13][14] |
| Plate height in the 22-level cassette | ≤ 17 mm including the lid | 23 mm pitch [4][8] |
| Slot choice | the plate's own slot; never a slot that the inventory marks occupied | 06163 / 00015 errors [6][11] |
| After an error | read the error flag and DM200, log, reset (`ST 1900`) only if the shovel is empty | [11] |
| On the real device | **never call `sync_for()`** | shared/utils/stx_sim.py |

---

## Sources

1. Brooks Automation, *PreciseFlex 400 Robots – User Manual*, 615287 Rev C (2025): specs, gripper, safety,
   example risk assessment.
   https://manuals.brooks.com/getmedia/968fcb26-d347-4404-b9ab-bbd910447975/PreciseFlex_400.pdf
2. Brooks, *TCP Command Server release notes* (3.0D5, Dec 2025).
   https://manuals.brooks.com/getmedia/ffc8b2cd-53b8-41c5-bd8b-21237239b704/TCS_Release_Notes_12-15-25.txt
3. Brooks GPL error code reference: robot errors and servo errors.
   https://www2.brooksautomation.com/Controller_Software/Software_Reference/GPL_Error_Code/robot_errors.htm ·
   https://www2.brooksautomation.com/Controller_Software/Software_Reference/GPL_Error_Code/servo_errors.htm
4. PyLabRobot: PreciseFlex driver (`pylabrobot/brooks/precise_flex/driver/{master,features/arm,features/gripper}.py`)
   and Liconic backend (`pylabrobot/legacy/storage/liconic/`).
   https://github.com/PyLabRobot/pylabrobot/tree/main/pylabrobot/brooks/precise_flex ·
   https://github.com/PyLabRobot/pylabrobot/tree/main/pylabrobot/legacy/storage/liconic
5. AD-SDL (Argonne RPL) `pf400_module`: `pf400.py`, `pf400_constants.py`, TCS instructions.
   https://github.com/AD-SDL/pf400_module · lab page: https://rplab.readthedocs.io/en/latest/instruments/pf400.html
6. Science Corp. Galago tools: PF400 and Liconic drivers.
   https://github.com/sciencecorp/galago-tools (`tools/pf400/driver.py`, `tools/liconic/driver.py`)
7. Brooks PF400 product page. https://tw.brooks.com/preciseflex-robots/preciseflex-400
8. LiCONiC, *STX110 flyer* (12.2024): climate options, capacities, BT/SA dimensions, options.
   https://www.liconic.com/files_flyer/STX110_Flyer_2024.pdf · https://www.liconic.com/products/stx110.php
9. LiCONiC, *StoreX Series brochure*: climate codes, "loading times down to 6 seconds", recovery chart.
   https://www.liconic.com/storex.pdf · https://www.liconic.com/products/stx.php
10. LiCONiC product overview: https://www.liconic.com/files_flyer/Liconic_Product_Overview_2026.pdf (linked, not read in full)
11. LiCONiC, *StoreX Series operating manual* STX_V078 (2009): handling, gate, sensors, alarms, RS-232 commands,
    DM200 error codes, CO2 option. https://www.artisantg.com/info/liconic_stx_manual.pdf
12. LiCONiC, *StoreX STX40 datasheet* (2008): climate codes, BT/SA, "high speed handling (20 s)".
    https://www.artisantg.com/info/liconic_stx_datasheet.pdf
13. Molecular Devices, application note on temperature-controlled kinetics (plate equilibration 15–30 min).
    https://www.moleculardevices.com/en/assets/app-note/br/temperature-controlled-kinetics-with-spectramax-microplate-readers
14. Thermo Fisher, "Can you reduce the edge effect in your cultures?"
    https://thermofisher.com/blog/cellculture/can-you-reduce-the-edge-effect-in-your-cultures
15. Thermo Fisher, "Optimizing cell culture conditions in automated incubation workflows".
    https://www.thermofisher.com/blog/connectedlab/optimizing-cell-culture-conditions-automated-incubation
