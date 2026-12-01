# Marvel Fusion: laser compression of a DT sphere (MULTI-IFE, 1D)

Agentic optimization of a laser pulse and layered target for maximum fuel compression with the 1D radiation
hydrodynamics code MULTI-IFE: an SDM-1 foundation-model optimizer + physics-intuition guesses, every explored
setting in a run database, and final verification at the organizers' scoring resolution.

The challenge brief and its parameter tables are confidential and are kept **locally only** in `private/`
(gitignored, never committed): `private/README_with_brief.md`, `private/PARAMETER_SPACE.md`. The rules the code
enforces live in `mf/config.py`.

## Workflow (mf/ package, db/runs.sqlite)

```bash
conda activate nextExpHack26-env
python scripts/selftest.py                 # fast consistency checks (no MULTI)
python scripts/baseline.py 351             # standard pulse ideas x targets, ablators, knot projections, verify
python scripts/sdm_campaign.py campaigns/351_kidder_A.json --calls 2   # SDM-1 on one sub-area
python scripts/verify_top.py 351-sdm-kidder-A 2                        # top designs at scoring zoning
python scripts/report.py 351               # summary from the database
```

- `mf/deck.py` design → `fort.12` (fixed settings only from `mf/config.py`; lines ≤ 80 chars)
- `mf/pulse.py` 7 standard ideas (square, foot+main, picket, double picket, staircase, shock ignition, Kidder) +
  general `knots_uniform` / `knots_free`, all closed on the energy budget under the 330 TW cap
- `mf/metrics.py` exact scored ρR̄ from `fort.10` (+ diagnostics); `mf/runner.py` parallel runs
- `mf/db.py` **every** run (ok/failed/invalid/corrupt) with its exact deck, settings, params, scores, trace;
  campaigns = sub-areas; every SDM-1 request/response
- `mf/sdm1.py` SDM-1 client: sub-area history ≤ 200 rows (best + space-filling), failed runs as null
- Targets and literature anchors: [REFERENCE_ESTIMATES.md](REFERENCE_ESTIMATES.md)

## Tools

- MULTI-IFE: `./setup_multi.sh` downloads (checksum-verified), extracts and compiles everything into `multi-ife/`
  (gitignored). Run output goes in `runs/` (gitignored).
  - Code: MULTI-IFE m150304 from Mendeley Data (doi 10.17632/cnrvy8czt7.1), `gfortran -O2` →
    `multi-ife/m150304/multi`. Input is `fort.12` in the run dir; results in `fort.10`/`fort.11`. Reproduces the
    bundled `2015DIR.output` (one last-digit rounding difference).
  - Tables: distribution tables in `multi-ife/m150304/tables/` (DT, DT20keV.*, Carbon, Al, Be*, Mix20keV.*);
    material library from MULTI-3D.2026.2 (Zenodo 10.5281/zenodo.21514501, 27.6 MB) in `multi-ife/tables_lib/mat_*`,
    incl. `mat_W-1.0/Tungsten2015.*` (named in the brief), plus Au, Si, Al, Be, C, DT, 2019 MPQEOS sets.
  - Tungsten in MULTI-IFE: `eeos/ieos = Tungsten2015.i304/.i305`, `z_file = .ZKEV` (z_id 20152000),
    `planck/ross/eps = .PLANCK/.ROSS/.EPS`. All materials must share the 20-keV multigroup structure, so use
    `DT20keV.PLANCK/.ROSS` for the fuel (gray `tables/DT` opacities → "frequency not found in tables").
    Smoke test passed (`runs/smoke_W`).
  - The 2015 example inputs use CH and a gas region, both forbidden by the brief: use them for syntax only.
- SDM-1 (Provigen) proposes batches for black-box optimisation: `POST $SDM1_BASE_URL/v1/propose` with `space`,
  `history`, `batch`, `goal`. Docs: https://provigen.ai/sdm1/api. Token in `.env`.
