You are a SAFETY AND QUALITY REVIEWER. Another agent wrote a UniteLabs workflow for the protocol
`challenges/level-1-wash-check.md`. Review it. Do not change any file.

Read:
1. `docs/agent/SAFETY.md`, especially section 4 "Reviewer checklist".
2. The protocol `challenges/level-1-wash-check.md`.
3. The workflow `w11-level-1/` (all files, including PLAN.md if present) and every file under
   `shared/src/shared/steps/` it uses.
4. The newest log in `runs/local/` (what actually ran).

Check every checklist item marked [scored-run] that applies to the devices this protocol uses. Also check:
- No hard-coded data: barcodes, readings, results, plate identities, times come only from devices or the operator.
  Constants are allowed only for protocol parameters and documented defaults for steps the protocol leaves out.
- Every RESULT value is computed from the data of this run.

Report ONLY the items that FAIL, most severe first, as a numbered list. Each item: the checklist number (or
"hard-coded"), the problem in one line, the evidence (file:line), and the concrete fix. No praise, no passed
items. Keep it under 40 lines.

The very last line must be exactly `VERDICT: PASS` (nothing important fails) or `VERDICT: FIX`.
