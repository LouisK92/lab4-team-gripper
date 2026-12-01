# Devil's-advocate review: agent v0, level 1 (2026-12-01)

6 independent read-only reviewers: 3 personas (hackathon judge, senior lab-automation engineer, bench operator)
× 2 perspectives (assay science / data integrity, software reliability / human factors). Input: attempts
`122223Z`, `131009Z`, `131401Z` (all 20/20 on our checker); `132000Z` finished later and matches the pattern.
De-duplicated and grouped below. **Count** = how many of the 6 reviewers raised it independently.
✔ = verified by grep/code reading after the review.

## A. Our harness and checker (affects every measurement we make)

| # | Problem | Count | Fix |
|---|---|---|---|
| A1 | ✔ `LOCAL_OPERATOR=auto` fills text fields the protocol does not name (`LOCAL-X-001`) and Literals with their first value. The scored operator leaves them empty, so a workflow with an extra required field passes locally and hangs in the scored run (gate fail). | 4 | auto mode: fill only protocol-named fields + bools; raise on other required fields |
| A2 | Barcode is always `LOCAL-BARCODE-001` and the sim readings are identical every run, so a workflow with hard-coded plate/readings passes all result checks. | 3 | random barcode per run; record every device call + reply, recompute RESULT from the recording |
| A3 | Code/log checks are text search: no order, no parameters; `log_ends_retracted` matches "extend" inside the prompt "extended carrier"; check 17 matches any 500 and 60; check 12 (`release in finally`) rewards an unsafe pattern (see C2). | 6 | checks on a recorded device-call sequence instead of text |
| A4 | Only local runs: the platform pause/resume path, `with_initial_data`, `description=` were never exercised. Local `operator_confirm(*args, **kwargs)` accepts arguments the SDK rejects. | 4 | one `--stage full` attempt per version; signature parity with the SDK |
| A5 | No error path was ever executed (all runs: happy path, instant answers). | 3 | fault-injection runs: device error, pause timeout, cancel, `confirmed=False`, NaN/OVER, empty barcode |
| A6 | Confounds: attempt 122223Z's patch contains the harness's own `operator_input.py` changes (scored as agent code); attempts ran on different repo commits; harness failures (read-only Prefect DB, killed `uv sync`) counted as agent iterations. | 3 | harness hash in meta.json; diff against the exact sandbox base; label harness-failed runs |
| A7 | The local-operator shim ships in `shared/` in the deploy bundle; if `LOCAL_OPERATOR` were set on a worker, prompts would answer themselves. | 2 | refuse auto mode outside local runs / keep it out of the bundle |

## B. The generated workflows: problems in all attempts (= missing instructions)

| # | Problem | Count |
|---|---|---|
| B1 | ✔ No `description=` on any form (0/4 attempts): on the platform the operator sees a bare `barcode` box; the instruction is only in the log. | 2 |
| B2 | ✔ Operator answers are not interlocks: `confirmed` is never read (0/4); `operator_confirm`'s field defaults to True. No way to report a problem. Trap: a yes/no field named `problem`/`abort` would be switched ON by the scripted operator and abort every scored run. | 3 |
| B3 | ✔ No explicit pause timeouts (0/4): default 3600 s vs. the 10 min scored-run limit. | 3 |
| B4 | Error paths: no ERROR log before cleanup; a failing cleanup can replace the original error; after a failure the operator gets the same "remove the plate" prompt as on success; RESULT/raw readings logged only after unload (lost if cleanup fails). | 4 |
| B5 | Carrier state on a pause timeout: extended (122223Z, 131009Z), or retracted without confirmation while the operator may be loading (131401Z). | 5 |
| B6 | Prompts (judge rubric 1): first prompt has no source ("from the bench"), no A1 orientation, no lid; last prompt "keep it" has no destination; no "hands clear, the clamp closes / the carrier retracts". | 4 |
| B7 | Result validity: no plausibility check (an empty carrier reads blank → `passed: true`; NaN handling differs: 122223Z writes invalid JSON); no provenance (timestamps, devices, read parameters, mix-to-read delay); nobody flags that the 0.005 OD threshold is below real-instrument noise (±10 mOD) or the "identical per column" sim artefact. | 6 |
| B8 | Code: `Client()` opened per call and never closed (131009Z, 131401Z); result maths in `workflow.py` (layer rule); every attempt writes its own incompatible `shared/steps/<device>` (names `reader`/`plate_reader`/`tecan`); agents fabricate `SUBMISSION.md` to satisfy `check.py`. | 5 |

## C. Real devices only (not scored; matters for the jury's "trust on real devices")

| # | Problem | Count |
|---|---|---|
| C1 | ✔ No `release()` before "place the plate" (0/4). Real ELM clamps are locked after power-on. (Sim scored start state: "Clamps are open", so the scored run is fine.) | 4 |
| C2 | `finally: release()` right after a failed shake, without stop/home/state check; the vendor says the clamp moves only at home. No ECO-ready poll, no device state read (0 state reads per run). | 4 |
| C3 | Read uses sim parameters (flashes 10; Tecan spec 25), no plate definition/lid; 122223Z uses acceleration 1 s (others 5). | 3 |
| C4 | Root cause: the agent never saw `docs/device-research/` (not in the sandbox). | 3 |

## Differences between attempts (safety-relevant)

- Reader error handling: 131009Z and 132000Z validate readings (96 wells, finite); 131401Z retracts after a
  barcode timeout (safer for the carrier, riskier for hands); 122223Z skips the final retract if the unload prompt
  times out and accepts NaN.
- Client handling: only 122223Z closes clients (`async with`).
- The prompts are almost word for word the same: the agents converge on one template.

## Reviewers' top fixes (consensus)

1. Make local tests as strict as the scored run: protocol-only operator fields, random barcode, recorded
   device calls, fault injection. Without this, 20/20 means little.
2. Ship a tested shared step library + safe-state pattern instead of letting each attempt write device code.
3. Instruction rules: prompt template (plate, from, to, A1, lid, what moves next, `description=`), explicit
   timeouts, error-path rules (log original error first, failure prompt ≠ success prompt), result validation +
   provenance + caveats. Give the agent the device research.
