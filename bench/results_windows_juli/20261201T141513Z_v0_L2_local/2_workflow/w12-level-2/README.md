# Level 2 spin down

This workflow mixes a validation plate, checks the operator's balance measurements,
spins the balanced plates, and reads all 96 sample wells at 492 nm.

For a local run, supply numeric weights through the scripted operator.
The local runner supplies a barcode if one is omitted.

```bash
LOCAL_OPERATOR=auto LOCAL_OPERATOR_ANSWERS='{"sample_plate_g":92.4,"counterweight_g":91.5}' tools/run_local.sh w12-level-2
```
