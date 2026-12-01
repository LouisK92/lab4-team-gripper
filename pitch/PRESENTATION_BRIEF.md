# Presentation brief: team-gripper, UniteLabs challenge (Next Experiment Hackathon, 2026-12-01)

**For the Claude session that builds the slides.** Build a 5-minute pitch deck (the jury gives 2 min demo +
1 min questions; we prepare 5 min of material and cut). Three sections, timings below. Everything in
`{{double braces}}` is a placeholder that will be filled in; keep the slot and its shape. Values marked
"current" are real but may still change.

## Context (one line for the title slide)

An AI agent turns a lab protocol written for people into a UniteLabs workflow that runs on (simulated) lab
devices. Our angle: **the workflow that "completes" is not the workflow you can trust.** We built the system
around the agent that finds and prevents the dangerous, confusing and untrustworthy workflows.

Jury criteria to hit: UI/UX, usability for operators, technical approach, presentation and vision, trust on real
devices.

---

## Section 1: The solution (1 min, 2 slides)

### Slide 1.1: Three ways a generated workflow goes wrong (even when it "completes")

| # | Priority | Example (one per priority, visual: a short code snippet or a lab sketch) |
|---|---|---|
| 1 | {{P1_TITLE}} (current: **Generated workflows can act unsafely when something goes wrong**) | {{P1_EXAMPLE}} (current: if the shake fails, the code releases the shaker clamp immediately, while the shaker may still spin; or the reader carrier retracts while the operator's hand is still loading the plate) |
| 2 | {{P2_TITLE}} (current: **The person at the bench gets unclear or missing instructions, so the run stalls or they do the wrong thing**) | {{P2_EXAMPLE}} (current, two bullets: "The operator's screen shows one empty box labelled 'barcode', with no word on which plate to move where." and "The workflow waits up to 1 hour for that answer, although the whole run must finish within 10 minutes.") |
| 3 | {{P3_TITLE}} (current: **The run says "completed", but it didn't do what the protocol asked**) | {{P3_EXAMPLE}} (current: the experiment "completed", but the centrifuge never ran: the agent only tested the case where the plates were unbalanced) |

Key message: all of these passed "it runs and logs a result".

### Slide 1.2: How we solve them

| Priority | Our solution | One-line mechanism |
|---|---|---|
| 1 | {{S1_TITLE}} (current: **Safety knowledge base + independent reviewer agent**) | {{S1_DETAIL}} (current: per-device safe states and error-path rules, a 42-item checklist; a second, read-only agent reviews every generated workflow and sends findings back to the author agent) |
| 2 | {{S2_TITLE}} (current: **Operator rules + a test operator as strict as the real one**) | {{S2_DETAIL}} (current: prompt template "which plate, from where, to where, A1, lid, what moves next", timeouts, forms with only the protocol's fields; locally a simulated operator with random answers that fails on hidden fields) |
| 3 | {{S3_TITLE}} (current: **Evidence-based results**) | {{S3_DETAIL}} (current: no hard-coded data, readings validated before a verdict, provenance in the result, every protocol branch exercised in testing) |

Visual: a pipeline diagram: protocol → author agent → workflow → reviewer agent (safety KB) → fix → local run on
the devices (strict test operator) → checks → deploy. Every attempt runs in an isolated sandbox and is recorded.

---

## Section 2: The demo (2 min, 2 to 3 slides)

Show the product fixing real mistakes. Each slide: the protocol line, the WRONG line the plain agent wrote, why it
is wrong, and the CORRECT line our system produced, side by side (left red, right green). One line of code each.

| # | Priority | Protocol says | Wrong (plain agent) | Why | Correct (our system) |
|---|---|---|---|---|---|
| D1 | 1 | {{D1_PROTOCOL}} | `{{D1_WRONG}}` | {{D1_WHY}} | `{{D1_RIGHT}}` |
| D2 | 2 | {{D2_PROTOCOL}} | `{{D2_WRONG}}` | {{D2_WHY}} | `{{D2_RIGHT}}` |
| D3 | 3 | {{D3_PROTOCOL}} | `{{D3_WRONG}}` | {{D3_WHY}} | `{{D3_RIGHT}}` |

Current candidates (to be replaced by the real v1 output):
- D1 wrong: `finally: await shaker.clamp_controller.release()` (released while the shaker may still spin).
- D2 wrong: `await ask_operator("Move the plate ... and enter the plate barcode.", PlateLoaded)` (no instructions on
  the form, default 1 h timeout).
- D3 wrong: `"passed": not above_threshold` computed without checking that a plate was read (empty carrier = pass).

Real v1 output (attempt `20261201T135936Z_v1_L1_local`, level 1). Show as code, wrong left, right right:

D1 (unsafe on failure)
```python
# plain agent
finally:
    await shaker.clamp_controller.release()      # opens while the shaker may still spin
```
```python
# our system
except BaseException:
    await stop_shaker(shaker)
    await home_shaker(shaker)
    await release_clamp(shaker)                  # only after stop and home
    raise                                        # the original error is kept
```

D2 (operator instructions)
```python
# plain agent
answer = await ask_operator("Enter the plate barcode.", PlateLoaded)   # empty form, waits up to 1 h
```
```python
# our system
answer = await ask_operator(prompt, PlateLoaded, timeout=120,
    description="Move the plate from the shaker to the reader carrier, A1 back left, then enter its barcode.")
if not answer.confirmed:
    raise ValueError("Plate loading was not confirmed")                 # a "no" stops the run
```

D3 (result matches the protocol), current candidate; to be replaced by the level 2 branch-test example if v2 shows it:
```python
# plain agent
"passed": not above_threshold                     # an empty carrier reads blank: "passed"
```
```python
# our system
if any(not isfinite(v) or not 0 <= v <= 4 for v in values):
    raise ValueError("Reader returned an invalid absorbance")
```

Optional: one screenshot/recording of the agent at work and the platform run view: {{DEMO_MEDIA}}.

---

## Section 3: The proof (2 min, 3 slides, one plot each)

### Slide 3.1: Reproducibility: same agent, same protocol, N runs

Plot: grouped bars per configuration: number of conceptually different workflows out of N runs (lower = more
reproducible), split into (a) different device-step sequence, (b) different parameters, (c) different error
handling.

```
{{TABLE_REPRO}}
config,level,n_runs,distinct_step_sequences,distinct_parameter_sets,distinct_error_handling
vanilla,1,{{}},{{}},{{}},{{}}
all_addons,1,{{}},{{}},{{}},{{}}
```

Current (vanilla, level 1, n=3): step sequence identical in 3/3; parameters 2 variants (shaker acceleration
1 s vs 5 s); error handling 3 variants (3, 4, 6 `finally` blocks; different carrier handling).

### Slide 3.2: Issues found per priority (the main result)

Plot: grouped bars, x = priority (1, 2, 3), bars = configuration, y = mean issues per workflow (error bars = min/max
over runs). Same independent reviewer scores every workflow (it does not know which configuration made it).

```
{{TABLE_ISSUES}}
config,level,run,p1_unsafe,p2_operator,p3_trust
vanilla,1,1,{{}},{{}},{{}}
vanilla,1,2,{{}},{{}},{{}}
vanilla,1,3,{{}},{{}},{{}}
safety_only,1,...
operator_only,1,...
results_only,1,...
all_addons,1,...
```

Configurations: vanilla (published repo + plain prompt), one add-on at a time (safety KB + reviewer / operator
rules + strict test operator / evidence-based results), all add-ons.

### Slide 3.3: Cost and coverage

Plot A: tokens and model calls per workflow, per configuration (does safety cost more?).
Plot B: levels covered: per level, completed / not completed for vanilla vs all add-ons.

```
{{TABLE_COST}}
config,level,run,minutes,model_calls,input_tokens_M,output_tokens_k,local_runs
```
```
{{TABLE_LEVELS}}
level,devices,vanilla_completed,all_addons_completed,notes
1,shaker+reader,{{}},{{}},
2,shaker+Hettich+reader,{{}},{{}},"vanilla: centrifuge path never tested"
3,shaker+reader,{{}},{{}},"read-disagreement branch never tested"
5,reader+operator forms,{{}},{{}},
4,arm+VSpin,{{}},{{}},
8,unseen request,{{}},{{}},
```

Current vanilla data (level 1, n=3): 3.9 / 6.0 / 5.0 min; 26 / 41 / 54 model calls; 1.0 / 1.7 / 2.3 M input tokens.
Current all add-ons (v1, level 1, n=1): 14.2 min; 115 model calls; 8.1 M input tokens; 4 local runs (incl. review + fix round).
Levels 2, 3, 5 (vanilla): all completed locally in 7 to 8 min.

### Closing slide: vision (15 s)

{{VISION}} (current: the same reviewer + knowledge base works for any device the UniteLabs connector library
supports; next: record every device call and fault-inject each step, so "safe on failure" is tested, not read.)

---

## Style

Clean, scientific, high-contrast; one message per slide; code in monospace with red/green diff colours; plots
simple (bars), labelled axes, n shown. No logos of other companies.

---

## How we generate the data (for the team / Claude Code, not for the slides)

Repo: `lab4/`. Every agent attempt: `agent/run_agent.sh --version <v> --level <N>` → `bench/results/<attempt>/`
(1_input, 2_workflow, 3_run, 4_eval, 5_agent). Attempts run in parallel; the device lock serializes device use.

1. **Configurations** (`agent/versions/`): `v0` = vanilla; `v1` = all add-ons. Single add-on variants (to build):
   `v1-safety` (SAFETY.md + review step only), `v1-operator` (operator rules only), `v1-results` (result rules
   only). Each = copy of v0 + one part of v1.
2. **Runs**: per configuration ≥ 3 runs on level 1 (and level 2 if time): about 6 to 8 min each, 15 runs in
   parallel ≈ 30 to 40 min wall clock (device lock queue).
3. **Issue counts (slide 3.2)**: one uniform evaluator: run the reviewer prompt (`agent/versions/v1/review_prompt.md`,
   read-only) on every attempt's final workflow, asking it to tag each finding P1/P2/P3. Count per attempt.
   The evaluator must not see the configuration name.
4. **Reproducibility (slide 3.1)**: from each attempt's `2_workflow/`: extract the ordered list of device SDK calls
   (`*_controller.<command>`) and their literal parameters, and the try/finally structure; count distinct variants.
5. **Cost (slide 3.3)**: `uv run bench/summarize.py` → `bench/RESULTS.md` and `4_eval/metrics.json`.
6. Export each table above as CSV into `pitch/data/` and paste into the slide session.
