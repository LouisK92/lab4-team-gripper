# Centrifuges: real-device research

Devices: **Hettich SBS 300 (R) Robotic** and **Agilent Microplate Centrifuge (VSpin) with Access2 loader**.
Purpose: safe parameter choices, implicit steps, error handling, and sim-vs-real differences for the ELISA
workflows. Read with `DEVICES.md` (sections "Hettich SBS 300" and "Agilent VSpin with Access2 loader").

Legend: **[src N]** = see Sources. **(uncertain)** = not confirmed by a primary source; treat as a guess.

---

## 1. Hettich SBS 300 / SBS 300 R Robotic

### 1.1 Specs and real limits

| Item | Real device | Source |
|---|---|---|
| Models | SBS 300 Robotic (8300, air cooled, **no active cooling**); SBS 300 R Robotic (8305, external liquid chiller) | [1][2] |
| Max speed / RCF | 6,300 rpm / 4,615 × g (some translated sheets say 4,593 × g) | [1][2][3] |
| Rotor | Swing-out, 2-place, 90° swing angle, rotor 8322-R + buckets 8330-R/2 | [1][2] |
| Radius | 104 mm (both MS and DWP plates) | [1] |
| Plates | 2 SBS plates, max **128 × 86 × 46 mm** (MS) / 44.5 mm (DWP) | [1] |
| Density of material | max 1.2 kg/dm³ (above that: reduce speed by √(1.2/ρ), Hettich general rule) | [1][6] |
| Imbalance | "Imbalance tolerance 50 g"; "Imbalance switch-off" | [1][2] |
| Run-up / run-down (braked) | 63 s / 29 s (at max speed, fastest levels) | [1][2] |
| Acc./brake levels | 9 levels each (stated for Hettich robotic line; MIKRO 220 sheet) | [2] |
| Hatch | Front or top loading hatch, opening time < 6 s, overcurrent limitation on closing; hatch stops and reopens if blocked | [1][7] |
| Positioning | Fast + slow positioning mode, 5 s positioning time, accuracy ±0.5° | [1] |
| Safety | Automatic rotor recognition, imbalance switch-off, overtemperature fuse, key switch for manual operation, optional error display | [1] |
| Interface | RS-232 (Hettich serial protocol; the "C-Control" connector name is UniteLabs', no public protocol doc found) | [1][4] |
| Temperature (R only) | Recommended chiller JULABO MAGIO MX-2500F. Pre-cool to 4 °C takes **18 min** (at 800 rpm, 22 °C room). Lowest reachable: **6 °C at 3,000 × g, 15 °C at 4,615 × g**. Rotor table lists 4 °C. No published upper limit (uncertain; sim allows up to 40 °C) | [2][4] |
| Plate RCF | "The max. permissible RCF for the microtiter plates used should be verified with the individual manufacturers." | [1] |

### 1.2 Balancing

- Hettich states an imbalance **tolerance of 50 g** for the SBS 300 Robotic [1]. The protocol's **2 g** rule is far
  stricter, which is good: keep it. A larger difference does not trip the switch-off, but it adds bearing
  wear and vibration on a robot-loaded bench.
- Always load **both positions**: sample plate opposite a counterweight plate of the same plate type, with the
  same filled volume (water) and the same lid/seal state. There is no balance in the workcell, so the workflow
  can only enforce "same labware + same volume" and should log the assumption. Make sure an operator confirms
  the counterweight mass at setup.
- On imbalance the real device switches off (it brakes to stop) and reports `IMBALANCE`. Remedy in Hettich
  manuals: open lid, check loading, repeat; if it persists, mains reset [6]. **The simulation does not model
  imbalance.**

### 1.3 Implicit / prerequisite steps (real device)

1. Power on, rotor recognition happens at **each start** [5]. Run is cancelled if the rotor changed.
2. (R only) Pre-cool before the plate goes in: start the chiller ≥ 20 min before the spin (18 min to 4 °C [4]).
   Make sure the target is reachable at the chosen RCF (≥ 6 °C at 3,000 × g).
3. `move_to(position=n)` with the rotor at standstill → `door_controller.open()` → arm places plate →
   repeat for the other position (counterweight) → **`door_controller.close()` before `start()`**.
4. Plate orientation: A1 in a consistent corner for both plates (uncertain whether Hettich specifies one; the
   swing bucket makes it irrelevant for balance but matters for downstream reader steps).
5. `update(...)` all run parameters, read back with `get_config()` and compare (verify-before-start).
6. `start()` → wait for standstill → `move_to(n)` (also ends positioning mode) → open door → unload → close
   door (closed door is the safe idle state; keeps dust out and stops hands/arm entering).
7. Lid/door opens only at standstill with power on [7]. After power failure: manual emergency release (key /
   service only), not something the workflow can do.

### 1.4 Error states and recovery (from Hettich robotic manuals; SBS-specific list not public)

| Error | Meaning | Recovery / workflow action |
|---|---|---|
| IMBALANCE | uneven load, or lid lock error | Stop workflow, open door, check balance, re-run once; then human |
| Hatch / POS-ERROR (40–49, 48.x light barrier) | hatch blocked or positioning fault | Do not retry blindly; human check of arm/gripper position |
| ROTORCODE / rotor recognition | wrong/unknown rotor | Human; never override |
| N > MAX / N < MIN, TACHO, CONTROL-ERROR, FU/CCI | speed / electronics | Mains reset (off ≥ 10 s) by human, then repeat |
| MAINS INTERRUPT | power failure during run | Run did not finish; repeat spin (sample integrity check) |
| Temperature errors (51–55, 97, 98) | overtemperature / cooling | Let cool, human |
| Cycle counter (e.g. "CYCLES 5120 of 30000") | rotor/bucket service life | Max cycles must not be acknowledged by the agent; service interval is a human decision |

Source: ROTINA 380 / ROTANTA 460 Robotic manuals [5][6][7]; same Hettich control family, assumed similar for SBS
300 (uncertain).

### 1.5 Simulation vs real (Hettich)

| Topic | Simulation (`DEVICES.md`) | Real device |
|---|---|---|
| Ramp time | level 9 = 60 s, level 1 = 600 s, independent of target speed | 63 s run-up to **max** speed; to 1,000 × g it should be much shorter (uncertain exact) |
| Brake time | same formula as ramp (60 s at level 9) | 29 s from max speed, braked |
| Brake 0 | ~100 min | free coast, long but much shorter (uncertain) |
| Below cutoff | 2 rpm/s → high cutoff costs minutes | unknown; keep cutoff low anyway |
| Door | ~10 s | hatch < 6 s |
| `move_to` | ~4 s | ~5 s, ±0.5° |
| Imbalance | not simulated | 50 g tolerance, switch-off + error |
| Max cycles | 9,990 of 10,000, raises after 10 runs, agent can `acknowledge_max_cycles()` | cycle counter is a **service-life** limit for rotor/buckets; acknowledging/resetting is a human/service decision |
| Temperature | model `SBS_300_R`, ~1 °C/s, up to 40 °C | needs external chiller; 18 min to 4 °C; min temp depends on RCF; plain SBS 300 has no temperature control at all |
| Rotor recognition | `NoRotorError` only | recognition run at every start; can cancel the run |
| Light barriers / hatch obstruction | not simulated | hatch stops/reopens, POS-ERROR 48.x |

### 1.6 Recommended default parameters for workflows (Hettich)

| Parameter | Default | Why |
|---|---|---|
| `rcf_mode` | `True` | Protocols give × g; RCF is radius-independent |
| `target_rcf` | **300 × g** (spin-down); never > 1,000 × g for polystyrene ELISA plates without plate-maker confirmation | Collect droplets, remove bubbles; well below 4,615 × g |
| `target_speed` | rpm equivalent at 104 mm: 300 × g → 1,600; 500 × g → 2,070; 1,000 × g → 2,930 | sim requires both targets, consistent values |
| `radius` | value from `get_config()` (104 mm) | never hard-code a different rotor |
| `runtime` | **60 s** (range 30–120 s for spin-downs); **never 0** (0 = continuous) | |
| `time_at_speed` | `True` | runtime = time at force, matches protocol wording |
| `ramp` / `brake` | **9 / 9** for aqueous spin-downs; 5–7 brake if pellet/cells must not be disturbed | fastest; brake 0 is ~100 min in sim |
| `brake_cutoff_speed` | **50 rpm** | high cutoff wastes minutes (sim 2 rpm/s) |
| Temperature (R) | room temp (≈ 20–25 °C) unless protocol says otherwise; if 4 °C, pre-cool ≥ 20 min and keep RCF ≤ 3,000 × g | |
| Balance | counterweight in the other position, ≤ 2 g difference | protocol rule; real tolerance 50 g |
| Post-run | wait for standstill, `move_to`, open, unload, **close door** | safe idle |
| Max cycles | **fail and ask a human**; do not auto-acknowledge | service life |

---

## 2. Agilent Microplate Centrifuge (VSpin) with Access2 loader

### 2.1 Specs and real limits

| Item | Real device | Source |
|---|---|---|
| Speed / force | 0–**3,000 rpm**, max **1,000 × g** on the plate (VWorks: 0.1–1,006.2 × g) | [8][9][11] |
| Effective radius | ≈ 4 in / **10 cm** (PyLabRobot uses 10.0 cm, 3,000 rpm max) | [8][12] |
| Acceleration | 7.5 s from 0 to 3,000 rpm (≈ 400 rpm/s nominal) | [8][12] |
| Mounting limit | "Do not operate the VSpin above speeds of **1500 RPM** unless it is securely mounted to a structure approved by Agilent" (1,500 rpm ≈ **251 × g**, which is also the VWorks default RCF) | [9][10] |
| Plates | 2 buckets; max plate height **48.3 mm (1.90 in)**; deep-well plates allowed | [8] |
| Payload | max **250 g per bucket** (plate + contents) | [9] |
| Imbalance | buckets "must be balanced to within **10 grams**"; the VSpin will not spin unbalanced loads; hardware imbalance sensor | [9][12] |
| Door | motorised door, locked during spin; bucket lock; door-open / door-locked / bucket-lock sensors checked during spin | [12] |
| Weight | 34.7 kg with Access2 | [9] |
| Access2 loader | 3-axis gripper; y+ points toward the centrifuge door; plate height setting = bottom of plate to grip point; optical plate sensor on stage; bucket positions must be taught/calibrated | [10][12] |
| Interface | USB (FTDI, NMC/PIC-SERVO protocol); VWorks driver; SiLA driver listed by EQUIcon | [12][13] |

### 2.2 Balancing

- Real rule: ≤ **10 g** difference [9]. Protocol rule 2 g is stricter: keep it.
- VWorks counterweight modes [11]: **Fixed counterweight** (stays in centrifuge), **Interchangeable** (robot
  fetches it from a nest), **Use 2 protocol plates**. For a single ELISA plate use a fixed counterweight in the
  other bucket (same plate type, water to the same mass), loaded once at setup and recorded in the workflow.
- "Matching plate types does not guarantee balance. Verify that the two loads have equal total mass." [12]
- On imbalance the real device aborts the spin (imbalance input) [12]. **The simulation does not model it.**

### 2.3 Implicit / prerequisite steps (real device)

1. Mount check: only exceed 1,500 rpm if the unit is bolted to an Agilent-approved structure [9].
2. `initialize` + home rotor; ready = connected + initialized + homed + idle + no recovery flag [12].
3. Bucket 1 position must be calibrated once per device (else `BucketPositionNotCalibratedError`) [12].
4. Counterweight must already be in the other bucket (fixed counterweight) before the first sample.
5. Loading: rotor presents an **empty** bucket at the door, door opens, loader stage must hold the plate (A1
   orientation as taught; uncertain which corner, check the teach point), loader parked; `load(bucket)` [12].
6. Spin: door closes and locks, bucket unlocks, spin, then **rotor position is unknown** → re-home / present
   bucket before unload [12].
7. Unload: occupied bucket presented, stage **empty** (else collision risk) → `unload(bucket)` → arm takes plate
   from stage.
8. Lids: plates must fit under 48.3 mm with lid; sealed or lidded plates recommended to avoid aerosol/spill.

### 2.4 Error states and recovery

| Error | Real cause | Workflow action |
|---|---|---|
| `NotInitializedError` | connector restarted | `initialize(skip_autoloader=False)` then retry once |
| `NotInHomeError` | rotor not homed | `home()` then retry once |
| Imbalance during spin | > 10 g difference / plate not seated | stop, unload, human check; no auto-retry |
| Door open / door-lock lost during spin | interlock | abort, human |
| `NoPlateOnStageError` / `NoPlateInCentrifugeError` | plate missing / sensor | stop; do not repeat the arm move blindly (plate may be dropped) |
| `BucketPositionNotCalibratedError` | bucket not taught | human calibration ("do not force the rotor by hand") [12] |
| Servo position error / timeout | mechanical fault | `recovery_required`: human; do not continue [12] |
| E-stop | physical emergency stop is the authority [12] | human |

### 2.5 Simulation vs real (VSpin)

| Topic | Simulation | Real device |
|---|---|---|
| Max speed | **1,875 rpm** (≈ 393 × g at 10 cm) | 3,000 rpm / ~1,000 × g (only ≤ 1,500 rpm ≈ 251 × g if not bolted down) |
| Parameter unit | rpm (`speed`) | VWorks / PyLabRobot use × g; convert with r = 10 cm |
| Ramp time | `(rpm/60·8000)/(12903.2·accel)` → 19.4 s at 1,875 rpm | datasheet 7.5 s to 3,000 rpm (sim is slower; harmless) |
| Deceleration | instant | real braking takes seconds |
| `acceleration=0` | passes validation, then divides by zero | real APIs require > 0 (1–100 %) |
| Plate sensor | always reports a plate | real optical sensor → `NoPlateOnStageError` possible |
| Imbalance | not simulated | sensor, ≤ 10 g |
| Mounting limit | none | 1,500 rpm unless mounted |
| Timing | `initialize` 3.7 s, `load` 14 s, `unload` 10 s | unknown (uncertain), likely similar order |

### 2.6 Recommended default parameters for workflows (VSpin)

| Parameter | Default | Why |
|---|---|---|
| `speed` | **1,500 rpm** (≈ 250 × g) for spin-downs; max 1,875 in sim; never > 1,500 on the real unit unless mounting is confirmed | VWorks default 251 × g = 1,500 rpm mounting limit |
| 300 × g request | 1,640 rpm at 10 cm (fits sim, needs mounted real unit) | rpm = √(g / (1.118e-5 × 10)) |
| `duration` | **60 s** (30–120 s) | spin-down |
| `acceleration` / `deceleration` | **0.8 / 0.8** (PyLabRobot default); never 0 | sim divides by 0 |
| Counterweight | fixed counterweight in the other bucket, same plate type, ≤ 2 g | protocol; real 10 g |
| Before load | `initialize`, then `load` only to an empty bucket | |
| After spin | `unload` the same bucket, arm removes plate, stage left empty | safe idle |
| Plate | ≤ 48.3 mm high with lid, ≤ 250 g incl. contents | spec |

---

## 3. Shared guidance for ELISA plates

- **RCF ↔ rpm:** RCF = 1.118 × 10⁻⁶ × r(mm) × rpm². Hettich r = 104 mm: 300 × g = 1,606 rpm, 500 × g = 2,073 rpm,
  1,000 × g = 2,933 rpm. VSpin r ≈ 100 mm: 250 × g = 1,495 rpm, 300 × g = 1,638 rpm, 1,000 × g = 2,991 rpm.
- **Typical spins in ELISA / plate assays** (common lab practice, uncertain as a universal rule): brief spin-down
  to collect liquid and remove bubbles, **200–1,000 × g, 30–120 s**; 300 × g for 1 min is a safe default.
  Inverted "blot spins" after washing are done at low g, but are not robot-friendly: do not invent them.
- **Max RCF for polystyrene plates:** no general value from Corning/Greiner found. Polystyrene is stiff but brittle;
  plates crack if only the rim/ridges bear the load [14]. Hettich says to check the plate maker's limit [1]. Stay
  ≤ 1,000 × g for standard flat-bottom ELISA plates unless the datasheet of the exact plate allows more (uncertain).
- **Fill / spill:** spin with a lid or seal; swinging buckets keep the plate horizontal at speed, so no spill from
  the angle, but splashing at fast ramps is possible with overfilled wells.
- Protocol steps humans skip that the workflow should add: counterweight loaded; balance check; door closed
  before start and after unload; read back parameters before start; wait for standstill; pre-cool if cold
  spin; check plate height with lid; log every spin (RCF, rpm, time, ramp, brake, temp).

## Sources

1. Hettich, SBS 300 / 300 R Robotic datasheet (DS.0525-EN): https://www.hettichlab.com/downloadcenter/Products/Datasheets/SBS300-300R-Robotic_EN.pdf
2. Hettich, Automated centrifuges brochure (F 0923 EN): https://analytics-shop.com/media/Hersteller/Kataloge/hettich-gb/Hettich_Robotic_EN.pdf
3. Hettich, SBS 300 Robotic product page: https://www.hettichlab.com/en/product/sbs-300-robotic/
4. Hettich, SBS 300 R Robotic chiller sheet: https://www.hettichlab.com/downloadcenter/Products/Catalogs_Brochures/SBS300R-Robotic-Chiller_EN.pdf
5. Hettich ROTINA 380 Robotic manual (rotor recognition, cycle counter, speed reduction): https://www.manualslib.de/manual/522319/Hettich-Rotina-380-Robotic.html?page=77
6. Hettich ROTINA 380 Robotic manual, fault table: https://www.manualslib.de/manual/522319/Hettich-Rotina-380-Robotic.html?page=81
7. Hettich ROTANTA 460 Robotic manual, hatch/lid: https://www.manualslib.de/manual/529855/Hettich-Rotanta-460-Robotic.html?page=56
8. Agilent Microplate Centrifuge data sheet 5990-3484EN (via search snippets; Agilent blocks direct download): https://www.agilent.com/cs/library/datasheets/Public/5990-3484EN_LO.pdf
9. Agilent Microplate Centrifuge User Guide G5405-90001C / with Loader G5405-90002C (via search snippets): https://www.agilent.com/cs/library/usermanuals/public/G5405-90001C_CentrifugeUG_P_EN.pdf , https://www.agilent.com/cs/library/usermanuals/public/G5405-90002C_Centrifuge_wLoaderUG_EN.pdf
10. Agilent Automated Plate Centrifugation Protocol Guide G5590-90003A and loader quick guides (via search snippets): https://www.agilent.com/cs/library/usermanuals/public/G5590-90003A_PlateCentrifugation_ProtocolGuide.pdf
11. Agilent VWorks help, Centrifuge task: https://automation.help.agilent.com/AutomationSolutionsKB13/vworks4_ug/06_PlateHandling.10.02.html
12. PyLabRobot VSpin driver and docs: https://docs.pylabrobot.org/dev/user_guide/agilent/vspin/hello-world.html , https://github.com/PyLabRobot/pylabrobot/tree/main/pylabrobot/agilent/vspin
13. SiLA device list, VSpin: https://sila-standard.com/sila_device/vspin-centrifuge/
14. Enzyscreen, Centrifugation of polystyrene MTPs: https://enzyscreen.com/article/centrifugation-of-polystyrene-mtps

Not accessed: the full Agilent PDFs (HTTP 403) and an SBS 300-specific operating manual / RS-232 protocol (not
public). VSpin facts from [8][9][10] come from search-engine excerpts of those PDFs.
