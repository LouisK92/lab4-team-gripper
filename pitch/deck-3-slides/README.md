# Pitch deck, 3 slides, 2 minutes

Built from `pitch/PRESENTATION_BRIEF.md` and `pitch/data/`, cut to the organizers' structure:
1) the solution, 2) the demo, 3) the proof.

- `team-gripper-pitch.html`: all 3 slides in one file. Open it in a browser (F11 for full screen, scroll between
  slides). It loads its fonts from Google Fonts; offline it falls back to standard fonts.
- `source/`: the deck's files (`deck.json`, `deck.css`, one HTML file per slide). The speaker notes are the
  `<aside>` at the end of each slide file: about 35 s, 50 s, and 35 s.

## Open slots on slide 3

- `[Level 8, the unseen request: __]`
- `[Issues per workflow, plain agent against ours: __ against __]`

## Where the numbers come from

- 4 of 4 runs, 20 of 20 checks: `bench/RESULTS.md` (valid v0 runs on level 1).
- 12 kinds of problems, 6 reviewers: `bench/reviews/2026-12-01_v0_L1_devils_advocate.md`, sections B (8) and C (4).
- 5 issues, 2 fixed, 3 rejected; the 3 code examples: `pitch/PRESENTATION_BRIEF.md`, "Real v1 output".
- Time, model calls, tokens: `pitch/data/cost.csv`. Levels completed: `pitch/data/levels.csv`.
- "Three of them repeated on a second machine": v0 completed levels 1, 3 and 5 locally on a Windows laptop
  on 2026-12-01 (5.3, 6.5 and 4.4 min).

Not checked: whether any text runs past a slide edge at full size. Slide 2 is the dense one.

## Second version: `team-gripper-pitch-unitelabs-style.html`

The same 3 slides in the look of unitelabs.io (dark teal, warm off-white, orange accent, Geist fonts), with the
content turned to the strong sides. The last slide shows the two plots from `pitch/plots/` (it loads them from
`../plots/`, so it always shows the current ones). Open it in a browser: right arrow, space or a click for the
next slide, left arrow back, N for the speaker notes, F11 for full screen.

"24 → 14 issues per workflow" on the last slide is the mean total per workflow from `pitch/data/issues.csv` at
commit 85f3e94 (vanilla n=5, all add-ons n=3). Update it if the data changes.

`team-gripper-pitch.pdf` is this version as a PDF: 3 pages, 16:9, exported on 2026-12-01 at 15:53 CET with the
plots of commit 63aecb4. To make it again: open the HTML in Chrome, print, "Save as PDF" (the file has a print
layout with one slide per page).

## Latest version (2026-12-01, 16:13 CET): `team-gripper-pitch-unitelabs-style.{html,pdf,pptx}`

These three files match each other: device line drawings on slides 1 and 2, and the two graphs on slide 3 redrawn
as vector graphics from `pitch/data/issues.csv` and `pitch/data/cost.csv` (plain agent, safety review only, all
add-ons; the "device notes only" runs are not shown). The `.pptx` holds one picture per slide plus the speaker
notes. `team-gripper-pitch.pdf` and `team-gripper-pitch.html` are earlier versions.
