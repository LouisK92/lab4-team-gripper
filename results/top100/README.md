# Top 100 runs (Marvel Fusion, MULTI-IFE m150304)

Best 100 successful runs by the scored compression rhoR_bar (g/cm2), exported from `db/runs.sqlite`.
Selection: runs recorded before campaign `351-sdm-tungsten-W` (run id < 2284); targets containing Al, Au, W excluded; identical re-runs (same design and settings) listed once. Both search-grid (`coarse`) and organisers' scoring-grid (`scoring`) runs are listed; the `zoning` column says which.

- `top100_runs.csv`: one row per run (score, grid, campaign, sizes, layers, energy, peak time/density)
- `top100_runs.json`: full records (optimizer params, resolved design incl. pulse table, all settings, diagnostics)
- `decks/run_<id>.fort.12`: the exact MULTI-IFE input of each run (re-run with the m150304 binary in a directory with `tables/` and `lib/` linked as in `mf/runner.py`)

Regenerate: `python scripts/export_top.py --n 100`
