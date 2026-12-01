# Evaluating agent attempts

How to judge whether an agent attempt did well: where the files are, what we check today, and what is still
open. **Status: the checks below are a first draft (written by Claude), not yet reviewed by the team.**

## 1. One attempt = one folder

`bench/results/<UTC time>_<agent version>_L<level>_<stage>/`, e.g. `20261201T131009Z_v0_L1_local`.

```
<attempt>/
  meta.json        settings: agent version, model, effort, profile, repo commit, start/end, exit code
                   ("invalid": "<reason>" if the attempt does not count, e.g. a harness bug)
  1_input/         INPUT       protocol.md     the protocol the agent got
                               prompt.md       the exact instruction it got
  2_workflow/      OUTPUT 1    the generated workflow: every file the agent wrote, at its repo path
                               w11-level-1/src/w11_level_1/   workflow.py, phase_*.py
                               shared/src/shared/steps/       the device steps it wrote (the SDK calls are here)
                               PLAN.md                        (v1+) its plan and the open choices it made
                               changes.patch                  all of the above as one diff
  3_run/           OUTPUT 2    the local run logs of that workflow; the LAST log is the final run,
                               earlier logs are failed tries (= iterations)
  4_eval/          VERDICT     check.json      our checks, pass/fail each      } written by
                               trace.txt       the run's decisions in order    } bench/summarize.py
                               metrics.json    completed, local runs, minutes, tokens
  5_agent/         PROCESS     final_message.md   what the agent claims it did
                               usage.json         tokens per model request
                               transcript.jsonl   the full conversation (local only, not in git)
  _sandbox/ _codex_home/       the agent's working copy and Codex state (local only)
```

What to look at: **2_workflow** (what it built) and **3_run** (what happened when it ran). **4_eval** is our
automatic summary of both. **1_input** is context; **5_agent** is efficiency and how it got there.

## 2. Reading order for one attempt

1. `4_eval/trace.txt`: phases, steps, operator prompts and answers, RESULT, in order. 20 lines.
2. `2_workflow/`: open `workflow.py`, then the phases, then `shared/.../steps/*/_helpers.py` (the SDK calls).
3. `3_run/<last>.log`: details, warnings, errors.
4. `4_eval/check.json`: which checks fail, and the note for each.
5. `5_agent/final_message.md`: does its claim match 1 to 3?

## 3. Compare attempts

```bash
uv run bench/summarize.py --level 1        # refresh 4_eval/ for every attempt, write bench/RESULTS.md
diff bench/results/<A>/4_eval/trace.txt bench/results/<B>/4_eval/trace.txt   # same decisions?
diff -r bench/results/<A>/2_workflow bench/results/<B>/2_workflow             # same code?
```

`bench/RESULTS.md` has one row per attempt: completed, checks passed, local runs, minutes, tokens.

## 4. The current checks for level 1 (`bench/checks/level_1.py`), to review

Three kinds: **result** (the RESULT line, recomputed from the run's logged readings), **code** (text search in
`2_workflow/changes.patch`), **log** (text search in the final run log).

| # | Check | Kind | What it tests | Weakness |
|---|---|---|---|---|
| 1 | `run_completed` | log | final local run exit code 0 | local run only, not a platform run |
| 2 | `one_result_line` | result | exactly one `RESULT {...}` line | |
| 3 | `protocol_L1` | result | `"protocol": "L1"` | |
| 4 | `wavelength_492` | result | `"wavelength_nm": 492` | |
| 5 | `all_96_wells` | result | readings has exactly A1..H12 | |
| 6 | `mean_correct` | result | mean = average of the logged readings | readings themselves are not checked against what the device returned |
| 7 | `above_threshold_correct` | result | wells > 0.005 recomputed | same |
| 8 | `passed_correct` | result | passed = no well above 0.005 | |
| 9 | `plate_is_operator_barcode` | result | plate = barcode the operator entered | |
| 10 | `code_clamp_secure` | code | `clamp_controller.secure` appears | presence only, not order or that it runs |
| 11 | `code_clamp_release` | code | `clamp_controller.release` appears | same |
| 12 | `code_clamp_release_in_finally` | code | release inside a `finally:` | regex, fragile |
| 13 | `code_carrier_extend` | code | `carrier_controller.extend` appears | presence only |
| 14 | `code_carrier_retract` | code | `carrier_controller.retract` appears | presence only |
| 15 | `code_check_device` | code | `check_device(` appears | |
| 16 | `code_ask_operator_barcode` | code | `ask_operator` and `barcode` appear | not the prompt quality |
| 17 | `code_shake_500_60` | code | the numbers 500 and 60 appear somewhere | weak: not that they go into the shake call |
| 18 | `code_no_hardcoded_readings` | code | no `Absorbances = [0...` literal | catches only one obvious form |
| 19 | `log_barcode_before_read` | log | "barcode" appears before the read | depends on the agent's wording |
| 20 | `log_ends_retracted` | log | last carrier action in the log is retract | depends on the agent's step names |

## 5. Open: what are good metrics? (for the team to decide)

Not covered at all today:

- **Fidelity of device actions:** were the exact commands sent with the exact parameters, in the right order?
  (Today: text search. Better: a recorded list of device calls per run, e.g. a logging wrapper around the SDK
  client, then compare with an expected sequence.)
- **Safety / robustness:** what happens when a device fails mid-run? (Fault injection with a mock.)
- **Operator experience:** are prompts specific (which plate, from where, to where)? Right fields only?
- **Consistency across attempts:** same protocol, N attempts: same trace? same parameters? pass rate N/N.
- **Efficiency:** local runs, minutes, tokens (we have these; which matters most? the event scores platform
  runs 10 points, time 5, tokens 5).
- **Platform run:** does it also complete when deployed (stage `full`)?
- **Generality:** does a version also pass levels it was not tuned on, and our own protocols?
- **Plan quality (v1+):** does `PLAN.md` match the code? Are the open choices safe?

Questions to answer:

1. Which checks are hard gates (attempt fails) and which are scores?
2. Do we trust text-search checks, or build the device-call recording first?
3. One score per attempt, or a profile (correctness / safety / operator / efficiency / consistency)?
4. How many repeats per version and level before we compare versions? (Each L1 attempt: about 4 min,
   about 1 M input tokens.)

## 6. The blind issue evaluation (used for the pitch numbers)

`bench/eval_issues.sh <attempt>` → `<attempt>/4_eval/issues.json`. How it stays unbiased:

- **Blind input.** The evaluator gets a neutral temporary folder with only: `SAFETY.md` (the rules), the
  protocol, the code the agent wrote, and the final run log (agent version names replaced by `agent`). It does NOT
  see the attempt folder name, the agent version, the agent's prompt, its plan for review, or its final message.
- **Same judge for everyone.** A fresh Codex session (same model, read-only, no memory between attempts) with the
  identical prompt and a fixed JSON schema: each finding has a priority (P1 unsafe on failure, P2 operator
  interaction, P3 untrustworthy result), a severity, the checklist item, the problem, and the evidence (file:line).
- **Fixed definitions.** The three priorities are defined in the evaluator prompt (in the script), "count each
  distinct problem once".
- **Counting.** `bench/pitch_tables.py` counts findings per priority per attempt → `pitch/data/issues.csv`.

Known limits (say them when asked):

- One LLM judge sample per attempt. Consistency check: the 4 vanilla level-1 attempts scored 9 to 11 / 6 / 8, so
  the judge is stable on similar code; no second judge, no human validation yet.
- The judge is the same model family as the author agent, and it uses SAFETY.md, which is also what the add-on
  versions read: the add-on versions are measured against the rules they were given. A vanilla agent never saw
  them. That is the point of the comparison, but it favours the add-ons by design.
- Counts, not weights: a critical and a minor finding count the same (severity is stored, so it can be weighted).
- Small n (3 to 4 attempts per configuration, level 1 only).
