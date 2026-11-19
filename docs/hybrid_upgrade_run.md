# Targeted-upgrade preliminary (Aim 5 pilot), 29 Oct 2026

## What was run
1. `scripts/make_hybrid_dsm.py` (rules: `config/hybrid_upgrade_config.json`) built four 0.5 m-grid DSMs:
   5 m block-mean DSM copied to the 0.5 m grid, with whole 5 m blocks replaced by the 0.5 m reference
   in order of distance to the nearest B point (no use of the 0.5 m data to choose blocks).
   Upgraded shares 0/5/10/20% of the 0.9801 km² domain (buffers ≈ 0/32/46/69 m round each point);
   summary in `tables/hybrid_upgrade_summary.csv`.
2. Shade: `scripts/umep_shadow_headless.py` re-executes the unchanged UMEP Daily Shadow Pattern functions
   (AST-extracted from the installed plugin, as `src/umep_core.py` does for SVF; no QGIS import, signing untouched).
   Validation (`--validate`) reproduced the existing GUI outputs bit-identically: June 0.5/1/5/30 m (27/27 steps each)
   and December 5 m (22/22). Hybrid outputs: `data/processed/shade/hybrid_XXpct/Shadow_20260621_HHMM_LST.tif` (git-ignored).
3. Scoring: `.venv/bin/python scripts/shade_extract_metrics.py --hybrid` → `tables/hybrid_metrics.csv`;
   `--regret-existing` → `tables/regret_existing.csv`; `scripts/make_pilot_figure_data.py` → `tables/pilot_figure_data.csv`.

## Optional GUI cross-check (not required; headless output is bit-identical on all validated inputs)
For each XX in 00, 05, 10, 20:
1. QGIS → Processing Toolbox → UMEP → Solar Radiation → Daily Shadow Pattern.
2. Building and ground DSM: `data/processed/shade/hybrid_XXpct/dsm_hybrid_XXpct.tif`; no vegetation DSM, no wall layers.
3. Date 2026-06-21; time interval 30 min; UTC +8; DST off; "one shadow" unticked.
4. Output folder: a NEW folder, e.g. `data/processed/shade/hybrid_XXpct_gui/` (do not overwrite the headless run).
5. Compare: `.venv/bin/python -c "import rasterio,numpy as np,glob,os; [print(os.path.basename(f), int((rasterio.open(f).read(1)!=rasterio.open(f.replace('_gui','')).read(1)).sum())) for f in sorted(glob.glob('data/processed/shade/hybrid_XXpct_gui/Shadow_*'))]"` → every count should be 0.

## Caveats
- The targeted rule upgrades around KNOWN decision points; a city searching for unknown hotspots cannot target this way.
- `hybrid_00pct` (5 m surface, 0.5 m shadow grid) differs from the native 5 m run, so part of the native 5 m bias comes from the 5 m shadow-casting grid itself.
- Prices are illustrative (evidence table), ignore minimum orders/processing; cost is linear in area by construction.
