# Real-device research: Tecan Infinite 200 PRO reader and QInstruments BioShake 3000-T elm

Purpose: inform the workflow agent about the behaviour of the REAL devices behind the simulated connectors
described in `DEVICES.md`, so that generated workflows are safe on real hardware. Every claim has a source
number (see [Sources](#sources)). Statements marked **(uncertain)** are inferences, typical values, or come
from a related instrument; check them on the real device before you trust them.

---

## 1. Tecan Infinite 200 PRO (absorbance)

### 1.1 Variants: F (filter) vs M (monochromator)

| Item | Infinite F200 PRO (filter) | Infinite M200 PRO (monochromator) | Source |
|---|---|---|---|
| Absorbance wavelength range | 230–1000 nm, only the filters installed in the slide | 230–1000 nm, 1 nm steps, no filter needed | [T1] §5.5 |
| Bandwidth | Set by the filter (absorbance filters are 2–10 nm band pass) | < 5 nm at ≤ 315 nm, < 9 nm above 315 nm (fixed) | [T1] §2.5, [T3] |
| Filter capacity | Filter slide with 4 positions; filters must be defined in i-control | n/a | [T3], [T6] |
| Wavelength accuracy | Depends on the filter | ≤ ±1.5 nm (λ > 315 nm) | [T1] §5.5 |
| Beam diameter in the well | 0.5 mm | 0.7 mm | [T1] §2.5, §4.8.2 |

The simulation ("filter 492 nm, 10 nm bandwidth, another wavelength raises `NoAbsorbanceFilterInstalledError`")
behaves like an **F200 PRO with one 492 nm filter**. Tecan lists 492, 620, 630 and 650 nm absorbance filters
for the Infinite 200 PRO [T6]. A real F200 PRO can read a reference wavelength only if the slide also holds a
620/630/650 nm filter.

### 1.2 Specifications and operating limits

| Parameter | Value | Source |
|---|---|---|
| Measurement range | 0–4 OD. Values above 4 OD are reported as `OVER`, not as a number | [T1] §2.5, §5.5 |
| Accuracy (96-well, 300–700 nm, 25 flashes) | 0–2 OD: < (1 % + 10 mOD); 2–3 OD: < 2.5 % | [T1] §5.5 |
| Baseline flatness | 10 mOD (1 σ) | [T1] §5.5, [T3] |
| Linearity | R² = 0.999 (0–2 OD) | [T3] |
| Precision | Infinite F200 PRO: depends on the filter. Infinite M200 PRO: < 0.2 % at 260 nm | [T3] |
| Spec conditions | "valid for measurements performed with **25 flashes** per well" | [T1] §5.5 |
| Flashes per well | 0/1–100 in i-control. With 1 flash, the plate does not stop ("on the fly") | [T2], [T1] §5.3.1 |
| Settle time | 0–1000 ms (the delay between the plate move and the read) | [T2] |
| Fastest 96-well read (1 flash, on the fly) | < 20 s, plate in/out not included | [T1] §5.9, [T3] |
| Read time, 96 wells × 25 flashes | **(uncertain)** about 30–60 s. Not published. Measure it on the real device and set the timeouts from that | — |
| Filter switch time (ratio/reference) | F: 250 ms between neighbouring filters; M: 150 ms | [T1] §4.7.2 |
| Plates | ANSI/SBS 6- to 384-well. **Max plate height 23 mm including the lid** | [T1] §4.1, §5.12.2 |
| Recommended fill | No less than 1/3 of the maximum well volume | [T1] §5.12.2 |
| Built-in shaking | Linear/orbital, 1–6 mm amplitude in 0.5 mm steps, 1–1000 s | [T1] §4.3 |
| Temperature control | 5 °C above ambient up to 42 °C | [T1] §4.3 |
| Ambient for operation | 15–30 °C, < 80 % RH, non-condensing | [T1] §5.2 |
| Reference measurement | Before each plate the reader measures a reference with the carrier out of the beam (automatic) | [T1] §2.5 |

### 1.3 Recommended settings for an OPD ELISA, stopped with acid, read at 492 nm

- **Wavelength 492 nm.** OPD stopped with 3 M HCl or 3 M H₂SO₄ (Sigma) or 2.5 M H₂SO₄ (Pierce) is read at
  492 nm (Pierce: 490 nm). Without a stop, it is read at 450 nm [E1][E2][E3].
- **Flashes: 25.** Tecan's own i-control example of an absorbance endpoint measurement uses "492 nm, 25 flashes,
  settle time 0 ms" [T2] §3.1. The accuracy specification also assumes 25 flashes [T1]. Tecan's guidance is to
  increase the flashes until the noise of the blank wells no longer improves [T1] §4.7.1. The simulation uses 10.
  A real run with 10 flashes works but is outside the spec conditions.
- **Settle time: 0 ms by default (Tecan example).** The IFU says the settle time is "critical for absorbance".
  The stop-and-go motion of the carrier makes the meniscus vibrate in 96-well and larger wells, so the values
  fluctuate [T1] §4.7.1. The manual of the Tecan Spark (a different reader) recommends 100–300 ms for formats
  of 96 wells and fewer [T7]. **(uncertain)** For read-to-read reproducibility on the Infinite, consider
  50–100 ms if the replicate reads disagree. This costs about 5–10 s per plate.
- **Reference wavelength: optional, 620–650 nm** (generic ELISA practice: subtracting a 620–650 nm reference is
  "recommended but not essential" [E4] **(uncertain, weak source)**). Constraints on the Infinite:
  - It needs a reference filter in the slide (F) [T2].
  - It is allowed only on the first absorbance strip [T1] §4.13.
  - It cannot be combined with Multiple Reads per Well [T1] §4.8.5.
  - On cuvettes it disables "apply blanking" [T1].

  In the simulation, use `reference_wavelength=0`, because only the 492 nm filter is installed.
- **Plate definition:** select the PDFX file that matches the real plate (for example `GRE96ft`, `NUN96ft`).
  The plate height in this file sets the clearance to the ceiling of the measurement chamber. With a wrong
  definition there is a **risk of collision and spill** [T1] §1, §4.1, §5.12.2. The simulation only takes
  `plate_layout="96"`.
- **Lid:** remove the lid for an absorbance read. **(uncertain, general practice)** A lid adds optical surfaces
  and condensation. If a lid stays on, i-control needs "Plate with cover", and the total height must stay
  ≤ 23 mm [T2][T1].
- **Shaking before the read:** the protocol mixes on the BioShake. The reader can also shake (orbital,
  1–6 mm) [T1]. Tecan's assay guide uses 180 s of orbital shaking with a 1 mm amplitude before an MTT
  absorbance read [T3]. If the plate shakes, keep a short pause or a settle time before the read so that the
  meniscus is flat.
- **Timing:** read promptly after the acid stop. **(uncertain)** The stopped OPD colour is described as "very
  stable", but no vendor gives a validated time window [E3]. Common lab practice is to read within about
  15–30 min, and one protocol says "within 15 minutes" [E5]. Log the stop→read interval.
- **Read-to-read reproducibility (level 3: 2 reads, 5 % threshold):** with 1 % + 10 mOD accuracy and a
  baseline noise of 10 mOD (1 σ), a relative difference |A−B|/mean is meaningless for wells near the blank.
  At 0.05 OD, 5 mOD of noise is already 10 %. Expect the low standards to dominate the 5 % metric on the
  real device **(inference from [T1])**. Make this visible in the report, for example the absolute
  difference beside the relative one.
- **Blank checks (level 1: pass if no well is above 0.005):** 0.005 OD is **below the instrument accuracy and
  baseline flatness** (10 mOD). A raw read of a clear polystyrene plate also has a non-zero material
  background **(uncertain, typically a few hundredths of an OD at 492 nm)**. On a real reader, this
  criterion fails for an empty, clean plate unless the read is blank-corrected. It is a sim-only threshold.
  Flag it.

### 1.4 Implicit and prerequisite steps that a protocol leaves out

1. **Connect and initialise.** Power-on does no initialisation. On connect, the software initialises the
   filter wheels, the Z-drive and the plate transport. **The plate transport is not moved out automatically**
   [T1] §4.2.1.
2. **Warm-up.** Tecan requires ≥ 15 min only for luminescence [T1] §5.6. No warm-up is specified for
   absorbance. **(uncertain)** A short idle time after power-on is good practice. After installation or
   transport, wait 3 h before power-on (condensation) [T1] §3.5.
3. **Carrier extend → place the plate → retract.** Tecan's "Plate Out/In" corresponds to the connector's
   `extend`/`retract`. A read while the plate is out gives error 32 "MTP is in Out-Position" [T1] §8. If no
   move-out follows the measurement, the plate stays inside [T2] §3.1. **Robot rule:** extend before the arm
   approaches. Retract only after the gripper has released the plate and the arm is back at `APPROACH` or
   further away, to avoid a collision or trapping the gripper.
4. **Orientation:** "Position of well A1 must be on the upper left side" when the plate sits on the carrier
   [T1] §4.1. Check that the arm's teach point and the plate-stand orientation agree.
5. **Lid off**, and the plate type matches the plate definition (height!).
6. **Condensation:** a cold plate (for example from 4 °C) that goes into the warm reader fogs the bottom of the
   plate. Droplets on the well walls scatter light (level 2 handles this with a spin-down). **(uncertain)**
   Equilibrate the plate to room temperature, or spin it, before the read.
7. **Lighting and lid:** error 11 "LID open" occurs if the transport or filter lid is open during a
   measurement, or if the room is very bright [T1] §8.
8. **End state:** carrier **retracted** and empty, or retracted with a plate that the workflow states. The
   level-1 spec requires a retracted carrier at the end.

### 1.5 Error and safe states

- The firmware errors are in [T1] §8. Relevant for automation:
  - 11: LID open
  - 15/16/17: X/Y/Z drive init error (plate transport hardware)
  - 32: MTP is in Out-Position
  - 36: checksum (USB)
  - 38: Instrument initialisation error
  - 42: **Instrument is locked** after a serious hardware problem, and **only a reboot** unlocks it
  - 44: step loss
  - 47: motor timeout
- **Safe state:** the carrier retracted, no measurement running, and the plate position known. On an error
  during a read, do not retry blindly. Ask the operator: the plate may be inside, and data may be partial.
- **Results:** an `OVER` value (> 4 OD) or a missing value has to be handled (null and a flag), not parsed as a
  number. The simulation never returns `OVER`.

### 1.6 Differences from the simulation (`DEVICES.md`)

| Topic | Simulation | Real device |
|---|---|---|
| Wavelengths | Only 492/10 nm. Others raise an error | F: the filters in the slide (up to 4). M: any 230–1000 nm |
| Reference wavelength | Must be 0 | Possible (620–650 nm) if available. Not with MRW. Only on the first strip |
| Flashes | 10 in the example | Spec valid at 25. Range up to 100 |
| Settle time | 0 | 0–1000 ms. Matters for 96-well (meniscus) |
| Plate definition | `"96"` | A PDFX with the plate height. A wrong one risks a collision or spill |
| Lid | Not modelled | Max 23 mm with the lid. "Plate with cover" setting |
| Plate sensing | None (reads an empty carrier) | No presence sensor either **(uncertain)**: an empty read gives plausible but wrong data. Confirm by barcode, operator, or plausibility checks |
| Values | Deterministic, column gradient 0–0.0082 | Noise ±(1 % + 10 mOD), plate background, `OVER` > 4 OD, drift |
| Read time | About 3.5 s for 2 wells | < 20 s for 96 wells with 1 flash. **(uncertain)** About 30–60 s with 25 flashes |
| Errors | `NoAbsorbanceFilterInstalledError` only | The firmware error list above, a locked state that needs a reboot, lid/light errors |
| Temperature/shaking in the reader | Not exposed | Available (not needed) |

### 1.7 Recommended default parameters for workflows (reader)

| Parameter | Simulation value | Real-device default | Notes |
|---|---|---|---|
| `wavelength` | 492 | 492 | OPD + acid stop [E1][E2] |
| `reference_wavelength` | 0 | 0, or 620/630/650 if such a filter is installed | Optional. Document the choice |
| `bandwidth` | 10 | The installed filter's bandwidth (F), or fixed ~9 nm (M) | Read it from the device or filter definition. Do not guess |
| `flashes` | 10 | 25 | Spec conditions [T1]. Tecan example [T2] |
| `settle_time` (ms) | 0 | 0 (Tecan example). 50–100 if read-to-read CV is poor **(uncertain)** | The meniscus effect [T1][T7] |
| `plate_layout` / plate def | `"96"` | A PDFX that matches the actual plate (for example `GRE96ft`) | The height matters for the chamber clearance |
| `wells` | All 96, A1…H12 | Same | Order results by `WellIds`, not by index |
| Lid | — | Off | ≤ 23 mm with the lid if it stays on |
| Before the read | `extend` → place → `retract` | Same, plus the arm clear before `retract`, A1 at upper left | — |
| After the read | `extend` → pick → `retract` | Same. End with the carrier retracted | — |
| Timeout per full-plate read | — | ≥ 120 s **(uncertain)** | Measure it once on the real device |
| Result validation | — | 96 values, finite, 0 ≤ OD ≤ 4, no `OVER`. Flag an all-identical column pattern | — |

---

## 2. QInstruments BioShake 3000-T elm

### 2.1 Specifications and operating limits

| Parameter | Value | Source |
|---|---|---|
| Speed | **200–3000 rpm**, 1 rpm resolution, ±25 rpm regulation. "Speed values below 200 RPM are possible, but not recommended" | [Q1], [Q2] |
| Lab-set speed limits | `setShakeSpeedLimitMin/Max` (saved in EEPROM, for example 400/2000 in the manual example). A target outside them is refused | [Q2] |
| Max speed by load (plate + adapter + liquid) | < 80 g: 3000; < 120 g: 2500; < 150 g: 2200; < 300 g: 1800; < 500 g: 1500; > 500 g: 1000 rpm. "Always start with low frequencies and iterate upwards." **Overload is not detected** | [Q1], [Q3] §5.3 |
| Orbit | Constant 2.0 mm diameter (amplitude 1 mm) | [Q1], [Q2] |
| Acceleration/deceleration | **1–30 s** (a ramp time, not rpm/s), 1 s resolution. Not saved: it must be set again after a restart | [Q1], [Q2] |
| Run time (`shakeOnWithRuntime`) | 0–999,999 s | [Q2] |
| Temperature | Room temperature to 99 °C, 0.1 °C resolution, ±0.1 °C; uniformity ±0.5 K at 45 °C; about 7 K/min. The reported temperature is that of the heating surface, not the sample | [Q1], [Q3] §5.4 |
| ELM (edge locking mechanism) | Diagonal, centred clamping, ±0.1 mm. Lock/unlock < 3 s, current-free in both states | [Q1], [Q2] |
| Zero/home position | Locked by a solenoid, ±0.1 mm, monitored by a sensor | [Q1], [Q4] |
| Plate skirt heights | 2.5 / 4.0 / 6.1 mm flange. The ELM pins must match the plate skirt | [Q4], [Q3] §4.2 |
| Boot | About 30 s after power-on or reset. The LED is red while it boots, then green | [Q2] §3.1, [Q3] §5.5 |
| Interface | RS-232, 9600 8N1, commands end with `<CR>`. SiLA driver from QInstruments | [Q2] |
| Operating environment | 5–45 °C, 10–80 % RH, non-condensing. **IP20: no protection against liquids** | [Q1] |

### 2.2 Recommended mixing for 96-well plates (100–300 µL)

- **QInstruments recommended mixing speeds, 96-well, diluted fluids, 2 mm orbit** [Q4]:

  | Fill | Speed |
  |---|---|
  | 10 % | 1800–2200 rpm |
  | 25 % | 1600–2000 rpm |
  | 50 % | 1400–1800 rpm |
  | 75 % | 1200–1600 rpm |

  A standard 96-well flat-bottom well holds about 350–390 µL **(uncertain, depends on the plate)**:
  - 100 µL ≈ 25–30 %
  - 200 µL ≈ 55 %
  - 300 µL ≈ 80 %

  These are the speeds for *vigorous* mixing. They are upper bounds, not safe defaults for an open plate that
  holds acid.
- **The lower bound is the critical frequency** (surface tension). Below it, the liquid surface stays flat and
  there is little mixing [L1]. An estimate with the Hermann/Büchs relation n_crit = √(σ·d / (4π·V·ρ·d₀)),
  for d = 6.9 mm well diameter [Q3], d₀ = 2 mm orbit and water, gives:

  | Volume | Critical speed |
  |---|---|
  | 100 µL | ≈ 840 rpm |
  | 150 µL | ≈ 690 rpm |
  | 200 µL | ≈ 600 rpm |
  | 300 µL | ≈ 490 rpm |

  An independent worked example gives 810 rpm for 100 µL with a 1 mm orbital radius (= 2 mm diameter)
  [L2]. **(uncertain: estimate; the contact angle on polystyrene and the buffer surface tension shift it.)**
  **Consequence:** the protocol speeds of 500–800 rpm are *spill-safe*, but they may be at or below the
  critical speed for 100–200 µL. "Mix 60 s at 500 rpm" may hardly move the liquid. Report this to the
  operator. Do not change the protocol on your own.
- **Acceleration:** a high acceleration raises the peak height of the liquid above the steady state and can
  spill [Q3] §5.3. Use moderate ramps. The manual's example uses 5 s [Q2] §3.5. A 3–5 s ramp is a reasonable
  default.
- **Spill and cross-contamination:** the vendor gives no maximum fill volume. Its safety rule is that the
  "liquid fill level is low enough so no liquid is spilled", with extra care for hazardous samples [Q3] §2.
  After the acid stop, the plate holds 2.5–3 M acid: keep the speed conservative (≤ ~1000 rpm at ≥ 200 µL)
  **(engineering judgement)**. Never shake a lidless plate with more than about 75 % fill at the speeds in the
  vendor table. The device is IP20, so spilled liquid can reach the electronics [Q1][Q3].

### 2.3 Implicit and prerequisite steps that a protocol leaves out

1. **Device ready:** after power-on or reset, wait about 30 s (boot, LED green). The state 99 means "boot
   running" [Q2].
2. **ECO mode:** in ECO mode the home position is **not locked** and the **ELM is deactivated**. All commands
   except `leaveEcoMode` return `e`. After `leaveEcoMode`, poll `getShakeState` until it is `3` (stopped, locked
   at home). The ok comes back before the device is ready [Q2] §3.1, §3.6. QInstruments recommends ECO mode
   when the shaker is idle > 15 min [Q2].
3. **Home before you touch the clamp:** "The ELM should only be used when the Tablar is in the home position.
   Otherwise, it does not open as wide as possible, and … the position of the Tablar will change, while
   opening" [Q2]. So before `release()`/`secure()`, make sure the shaker is stopped and homed (state 3). Call
   `home()` if it is not, for example after an emergency stop, which leaves it unlocked at an undefined
   position (state 9) [Q2].
4. **ELM startup position:** by default the ELM is **locked after startup** (`setElmStartupPosition`, saved in
   EEPROM) [Q2]. A workflow must **release before the arm places a plate**, and not assume an open clamp.
5. **Robot handover order:**
   - Place: shaker homed → ELM unlocked (state 3 = unlocked) → arm places the plate, opens the gripper, retracts
     to `APPROACH` → `secure()`.
   - Pick: shaker stopped/homed → `release()` → arm picks.

   The ELM pins move against the plate and present a pinch/collision hazard [Q3] §2.
6. **Verify after every set:** the vendor recommends that you check each set command with the matching get
   command, for example `getElmState` = 1 (locked) before shaking, and `getShakeState` = 3 after a stop [Q2]
   §3.1.
7. **Speed must be set before each start:** the target speed is reset to 0 after any stop, and the
   acceleration is lost after a restart [Q2]. (The connector presumably does this. **(uncertain)**)
8. **Temperature off:** `DEVICES.md` says leave it off. On a real device, also *check* that temperature control
   is off at the start (`getTempState` = 0). Someone may have left it on, and a heated plate changes the OPD
   kinetics. The heating surface can be hot: a burn risk [Q2][Q3].
9. **ELM pins match the plate skirt**, and a short test run without liquid with a new plate type [Q3] §4.1–4.2.

### 2.4 Error and safe states

- **State codes** (`getShakeState`) [Q2]:

  | Code | Meaning |
  |---|---|
  | 0 | Running |
  | 1 | Stop detected |
  | 2 | Braking |
  | **3** | **Stopped and locked at home (safe)** |
  | 5/6 | Accelerating/decelerating |
  | 7/8 | Decelerating to stop (at home) |
  | **9** | **Stopped, NOT locked (after an emergency stop)** |
  | 90 | ECO mode |
  | 99 | Booting |

- **ELM codes** (`getElmState`) [Q2]:

  | Code | Meaning |
  |---|---|
  | 0 | Undefined |
  | 1 | Locked |
  | 3 | Unlocked |
  | 9 | ELM error |

- **`e` return** does not always mean a device error. It also means the command does not fit the current
  state, for example:
  - shake with no speed set
  - already shaking
  - **ELM open**
  - ECO mode
  - unlock while already unlocked

  Use the get commands first [Q2] §3.6.
- **Device errors** go to an error list (`getErrorList`) and the LED turns red. **The device must be reset**
  (about 30 s) to clear the errors. If the reset does not help, contact service [Q2] §3.1, §3.4. Error codes
  relevant for automation:
  - 102: speed failure, for example a mechanical lock
  - 103/1041: not initialised or init failed
  - 1051: home not reached at stop
  - 1061: over speed
  - 2101: overheating
  - 304/305: ELM lock/unlock timeout
  - 306/307: ELM over current
- **Stop modes:**
  - `shakeOff`: decelerates over the ramp, goes home and **locks**. This is the normal stop.
  - `shakeEmergencyOff`: stops immediately at an undefined position and is **not locked**.
  - `shakeOffNonZeroPos`: does not go home.

  After an emergency stop, `home()` is mandatory before ELM movements or a robot pick [Q2].
- **Safe state (end of workflow or after an error):** not shaking, homed and locked (state 3), the ELM in a
  known state (locked with a plate during a hold; unlocked and empty at the end, or as the workflow states),
  temperature off. Optionally ECO mode after a long idle time. Never let the arm approach while the state is
  0/2/5–8.

### 2.5 Differences from the simulation (`DEVICES.md`)

| Topic | Simulation | Real device |
|---|---|---|
| Speed range | 100–2500 rpm | **200–3000 rpm** (< 200 "possible, not recommended"). It can also be narrowed by lab-set EEPROM limits. **100–199 rpm passes in the simulation but should not be used on real hardware** |
| Max speed by load | Not modelled | 1000–3000 rpm depending on the load weight. Overload is not detected |
| Acceleration | 1–10 s, not simulated | 1–30 s, real ramp. A high acceleration raises the liquid peak (spill) |
| Duration | 1–999,999 s | 0–999,999 s |
| Clamp | No plate sensing | No plate sensing either **(uncertain; the ELM reports position only, not presence)**. Must be homed to move correctly. Starts **locked** by default after power-on. Can report an ELM error (9) |
| ECO mode | `EcoModeActive` error, `leave_eco_mode()` | Plus: home not locked, the ELM disabled, and readiness only after polling for state 3 |
| Errors | "Reports no device errors" | An error list. The LED turns red. A reset (about 30 s) is needed. Possible power cycle |
| Emergency stop | Stops | Stops at an undefined position, **not locked**: needs `home()` |
| Boot | Instant | About 30 s |
| Temperature | Off, unused | Can be on from a previous user. A hot surface |
| Liquids | No spill model | IP20: a spill can damage the device |

### 2.6 Recommended default parameters for workflows (shaker)

| Parameter | Default | Notes |
|---|---|---|
| `speed` | As the protocol says (500–800 rpm here), clamped to [max(200, device min, lab limit min), min(device max, lab limit max, load limit)] | Never < 200 on real hardware. Flag protocol speeds below the critical frequency (≈ 600 rpm for 200 µL) as "may not mix" **(estimate)** |
| Upper bound for open plates with acid / ≥ 200 µL | ≤ 1000 rpm **(engineering judgement)** | The vendor table (1200–1800 rpm) is for vigorous mixing of diluted fluids |
| `acceleration` | 5 s (3–5 s acceptable) | The vendor example. Avoid 1–2 s with full wells |
| `duration` | As the protocol says (60–120 s) | Use `start_for_time`, not `start`/`stop`, so that the device stops itself |
| Temperature | Off. Verify at the start | — |
| Pre-shake checks | Not in ECO → shaker idle/homed (state 3) → plate placed → arm clear → `secure()` → ELM = locked | — |
| Post-shake | `start_for_time` returns → state 3 (homed, locked) → `release()` → arm picks | On failure or cancel: stop, `home()`, keep the clamp **secured** until the operator decides |
| Timeout | duration + 2 × acceleration + about 10 s | — |
| Idle > 15 min | Optional `setEcoMode` (vendor recommendation) | Then `leave_eco_mode()` + poll before the next use |

---

## 3. Cross-device points for "trust on real devices"

- **Order of operations around the robot:** a device is ready to receive a plate (reader carrier extended;
  shaker homed with the ELM open) **before** the arm moves in. A device only closes or moves (`retract`,
  `secure`) **after** the arm has released the plate and left. On any failure, leave plates clamped or inside,
  and ask the operator. Do not let the arm grab from a device in an unknown state.
- **Plate identity and orientation:** A1 at the upper left on the reader carrier [T1]. Neither device senses
  whether a plate is present, so add barcode, operator confirmation, or data-plausibility checks.
- **Acid-stopped plates:** treat them as hazardous. Use conservative shaking, no lids in the reader, and log
  the stop→read time.
- **Thresholds in the challenges that a real reader cannot meet:** 0.005 OD blank criterion (level 1), and
  the 5 % mean relative difference dominated by low-OD wells (level 3). Report them, do not hide them.

---

## Sources

- [T1] Tecan, *Instructions for Use for INFINITE 200 PRO Reader Family*, Doc. 30125944 Rev. 1.5, 2024-06 —
  https://www.tecan.com/hubfs/Knowledgebase/Manuals/Infinite%20200%20PRO/30125944_IFU_Infinite200-PRO_V1_5_English_German-Warnings.pdf
  (§2.5 absorbance optics, §3.5, §4.1, §4.2.1 startup, §4.3, §4.7 absorbance parameters, §4.8, §5.2/5.5/5.9
  specs, §5.12.2 plates, §8 error codes)
- [T2] Tecan, *Instructions for Use for i-control*, Doc. 30018668 Rev. 1.8, 2011-03 —
  https://sharedlab.bme.wisc.edu/labs/1002A/equipment/Tecan/I-control_Software.pdf (flashes 0–100, settle
  0–1000 ms, reference wavelength, "Plate with cover", §3.1 example 492 nm / 25 flashes / 0 ms, Move Plate)
- [T3] Tecan, *Assay guide* (Infinite M200 PRO / F200 PRO comparison and assay parameters) —
  https://www.cnsi.ucsb.edu/sites/default/files/2022-02/tecan_assayguide_customer_version.pdf
- [T4] Tecan Infinite 200 PRO manuals page — https://www.tecan.com/knowledge-portal/infinite-200-pro-manuals
- [T5] Tecan i-control product page — https://lifesciences.tecan.com/i-control?hsLang=en
- [T6] Tecan, Infinite 200 PRO fluorescence and absorbance filters —
  https://www.tecan.com/knowledge-portal/infinite-200-pro-fluorescence-and-absorbance-filters
- [T7] Tecan, *Spark Instructions for Use – Reference Guide*, 30124664 v2.1 (settle time 100–300 ms; a
  different instrument) — https://www.tecan.com/hubfs/Knowledgebase/Manuals/Spark%20series/30124664_IFU_SPARK_REF_ENGLISH_V2_1.pdf
- [T8] Example Infinite 200 PRO i-control export (absorbance 600 nm, 25 flashes, settle 0 ms) —
  https://static.igem.org/mediawiki/2021/9/9c/T--Brno_Czech_Republic--PROTOCOL-_table1tescan.pdf
- [Q1] QInstruments, *Technical Data Sheet BioShake 3000-T elm* (2016-0517) —
  https://www.qinstruments.com/fileadmin/Article/TECHNICAL-DATA-SHEET/2016-0517-TDS-BioShake_3000-T_elm-en.pdf
- [Q2] QInstruments, *Integration Manual* v010.8 (commands, state codes, ECO, ELM, error codes, example) —
  https://www.qinstruments.com/fileadmin/Article/MANUALS/Integration-manual-en.pdf
- [Q3] QInstruments, *BioShake 3000-T elm Operating Manual* v013.1 —
  https://www.qinstruments.com/fileadmin/Article/MANUALS/2016-0517-manual-BioShake_3000-T_elm-en.pdf
- [Q4] QInstruments, BioShake 3000-T elm product page (recommended mixing speeds by fill, stop time 3–30 s,
  SiLA driver) — https://www.qinstruments.com/automation/bioshake-3000-t-elm/
- [Q5] QInstruments support: software/driver to control the BioShake —
  https://qinstruments.freshdesk.com/support/solutions/articles/80000608320-what-software-or-driver-do-i-need-to-control-the-bioshake-
- [E1] Sigma-Aldrich, OPD tablets data sheet (P7288): stop with 3 M HCl or 3 M H₂SO₄, read 492 nm —
  https://b2b.sigmaaldrich.com/deepweb/assets/sigmaaldrich/product/documents/279/859/p7288dat-ms.pdf
- [E2] Sigma-Aldrich, SIGMAFAST OPD (P9187): 50 µL stop per 200 µL —
  https://perfqws.sigmaaldrich.com/deepweb/assets/sigmaaldrich/product/documents/671/455/p9187pis-ms.pdf
- [E3] Thermo Scientific, Pierce OPD user guide MAN0011188: 50–100 µL of 2.5 M H₂SO₄, read at 490 nm —
  https://assets.thermofisher.com/TFS-Assets/LSG/manuals/MAN0011188_OPD_UG.pdf ; "very stable" claim:
  https://www.selectscience.net/product/opd-tablets
- [E4] ELISA procedure (user-uploaded, weak source): reference 620–650 nm "recommended but not essential" —
  https://www.scribd.com/document/46398803/Elisa-Procedure
- [E5] US patent 7521202 protocol: OPD stopped with 3 N H₂SO₄, read at 490 nm within 15 min —
  https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7521202
- [E6] Qiagen ELISA bench guide (substrate/stop/wavelength table) —
  https://www.qiagen.com/us/knowledge-and-support/knowledge-hub/bench-guide/protein/protein-analysis/protein-assay-elisa
- [L1] Hermann, Lehmann, Büchs, "Characterization of gas–liquid mass transfer phenomena in microtiter plates",
  *Biotechnol. Bioeng.* 81(2):178–186 (2003), doi:10.1002/bit.10456 (critical shaking frequency)
- [L2] "Shake It or Shrink It: Mass Transport and Kinetics in Surface Bioassays Using Agitation and
  Microfluidics" (arXiv 2104.03558): 96-well, 100 µL, 1 mm orbital radius → about 810 rpm critical —
  https://arxiv.org/pdf/2104.03558
