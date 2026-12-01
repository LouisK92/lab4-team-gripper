# Tecan Infinite 200 Pro (plate reader)

Display name `Infinite 200 Pro - Sim <N>`. Features: `measurement_controller`, `carrier_controller`,
`filter_controller` [D].

## Commands [D]

| Command | Parameters | Returns |
|---|---|---|
| `carrier_controller.extend()`, `retract()` | none | nothing |
| `measurement_controller.read_absorbance(...)` | all 7 below | dict: `Wavelength`, `Bandwidth`, `WellIds`, `Absorbances` |

The only parameter set that the simulation accepts:

```python
await reader.measurement_controller.read_absorbance(
    wavelength=492, reference_wavelength=0, bandwidth=10, flashes=10, settle_time=0,
    plate_layout="96", wells=wells,  # the well names, e.g. all 96 from "A1" to "H12"
)
```

## Order

1. `extend()` so the operator or the arm can place the plate.
2. Arm clear of the carrier, then `retract()`.
3. `read_absorbance(...)`.
4. `extend()` to unload, plate removed, `retract()`. End every run with the carrier retracted.

## Errors

| You see | It means | Do this |
|---|---|---|
| `NoAbsorbanceFilterInstalledError` [D] | Wavelength or bandwidth is not the installed filter | Use 492 nm and bandwidth 10 |
| "No Absorbance (ABS) filter defined at ... Installed filters: ..." [U] | The same, in newer connector wording | Use the values the message lists |
| A filter message with excitation wavelength `0` [U] | The read started with the carrier out | `retract()`, then read again |
| "Value '...' is not in the set of allowed values" [U] | A parameter is outside its range | Use the parameter set above |
| "... is already executing" [U] | A read is still running | Wait for it. `measurement_controller.stop_reading()` ends it |
| "The reader is busy with a different operation" [U] | Another operation runs | Wait for it to finish |
| `ParameterError` | A parameter is missing | Give all 7, including `reference_wavelength=0` and `settle_time=0` |

## Result handling

- Pair values by name: `dict(zip(data["WellIds"], data["Absorbances"], strict=True))`. Do not rely on the order
  of your own well list.
- Compute every number in `RESULT` from the readings of this run. Nothing hard-coded.
- 2 reads of the same plate: do 2 full read commands; do not copy the first result.

## Simulation quirks [D]

- Every row of a column has the same value, from 0.0 in column 1 to about 0.0082 in column 12, on every read.
- The reader does not sense a plate: a read of an empty carrier succeeds.
- A read takes a few seconds (2 wells about 3.5 s).

## Safe state

Carrier retracted, no read running. On an error during a read, do not retry blindly: say where the plate is.

## Real device only [R]

Values above 4 OD come back as `OVER`, not as a number. Remove the lid. A1 is at the upper left on the carrier.
