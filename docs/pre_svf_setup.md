# Pre-SVF setup record

Date: 2026-10-27 (HKT). This record covers pre-SVF setup only. SVF was calculated afterwards; see [svf_methods.md](svf_methods.md). Headless UMEP audit was skipped at this stage; no code-signing changes.

## Reproduction

Use the project `.venv` built from `requirements-svf.txt`, from the repository root:

```bash
.venv/bin/python -m src.pre_svf
```

This executes `notebooks/02_pre_svf_setup.ipynb` with a temporary kernel specification pointing to that `.venv`, saves its outputs and regenerates the derived files. It does not execute or edit the P5 notebook. `src/p5_block_mean.py` copies P5's function verbatim; each run compares the function source against the original notebook. A second full execution produced byte-identical QA JSON, observer CSV values and GeoTIFF hashes.

## Domain and outputs

- CRS: EPSG:2326; bounds (west, south, east, north): `[835017.5, 819532.5, 836007.5, 820522.5]`.
- Upper-left origin: `[835017.5, 820522.5]`; core origin: `[835257.5, 820282.5]`. Width/height: 990 × 990 m.
- Requested buffer: 240 m; realised buffers (m): `{'west': 240.0, 'north': 240.0, 'east': 248.5, 'south': 251.0}`. Width/height rounding extends east/south only.
- Domain specification: `config/domain_spec.json`, with an identical local copy in `data/processed/pre_svf/`.
- Local rasters: `data/processed/pre_svf/dsm_{0p5,1,5,30}m.tif` and `dtm_0p5m.tif`.
- Local observer table: `data/processed/pre_svf/observers.csv`; identical committed copy: `data/verification/observers_pre_svf.csv`.
- Local QA/provenance: `data/processed/pre_svf/qa_report.json`; it records source and output hashes.

## Acceptance

| criterion | status | evidence |
| --- | --- | --- |
| P1 | SKIPPED | User instruction: no headless audit or code-signing changes |
| P2 | PASS | 240 m north/west anchor; 990 m width and height; EPSG:2326 |
| P3 | PASS | All core-origin edge offsets are zero |
| P4a | PASS | Original-support RMSE matches saved P5 outputs |
| P4b | PASS | Domain-core RMSE reported; zero changed interior pixels |
| P5 | PASS | 0 non-finite pixels across saved grids |
| P6 | PASS | 0/15 native observers buried; exact nDSM maximum recorded |
| P7 | PASS | 15 B IDs match; both observer CSV copies are byte-identical |
| P8 | POST-COMMIT CHECK | Checked separately after committing; do not infer cleanliness during notebook execution |

P8 is checked after committing. The two previously tracked PNG figures are removed from the Git index only; their original local files are preserved. Existing GDAL `.aux.xml` files are preserved and ignored. `figures/learning_core_layers.png` remains untracked.

## Core-support comparison

| res_m | p5_reproduced_rmse_m | domain_core_rmse_m | difference_m | changed_native_pixels | changed_interior_pixels |
| --- | --- | --- | --- | --- | --- |
| 1 | 4.979367792 | 4.979685811 | 0.000318019 | 998 | 0 |
| 5 | 10.874852449 | 10.878858364 | 0.004005915 | 10994 | 0 |
| 30 | 24.347108719 | 24.372225914 | 0.025117195 | 79394 | 0 |

P4a requires the original core-only support to reproduce the saved P5 RMSE within 0.001 m. P4b reports the common-domain result; it requires all changed pixels to lie in the original east/south partial-block footprints, with zero changed interior pixels. It does not require the two RMSE series to be equal. Outside-core elevations have not been removed to force agreement.

## Buried observers

| res_m | open | narrow | contrast | total |
| --- | --- | --- | --- | --- |
| 0.500000000 | 0 | 0 | 0 | 0 |
| 1 | 1 | 1 | 1 | 3 |
| 5 | 3 | 4 | 4 | 11 |
| 30 | 5 | 5 | 5 | 15 |

Each class has five fixed points. `z_obs = DTM_0.5 + 1.5 m`; `buried_r = DSM_r > z_obs` (strict greater-than). Heights use the containing pixel, without interpolation. No observer is moved, raised, discarded or replaced. Native DSM−DTM values agree with the existing verification table.

Exact native point nDSM range: -0.022730827332 to 0.152272701263 m. `['B_open_03']` exceeds 0.15 m before rounding; the maximum rounds to 0.15 m at two decimal places. The native non-burial test passes because all point DSM heights are below DTM + 1.5 m, not because all differences are strictly ≤0.15 m.

## Limits

This setup stage did not itself compute SVF. Buffer diagnostics from the later SVF run are in `data/verification/svf_buffer_convergence.csv` and `docs/svf_methods.md`. DSM/DTM are representations rather than independent truth. Desktop-only checkpoint verification and temporal mismatch remain limitations. Buried coarse-grid receptors cannot be treated as valid external-air pedestrian SVFs.
