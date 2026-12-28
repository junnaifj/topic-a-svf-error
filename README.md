# Mong Kok pilot: 3D surface resolution, shade and sky view factor

Jia Fu

This repository holds a completed pilot for a UNSW PhD project. It tests how 3D surface resolution affects street-level shade, sky view factor (SVF) and fixed-budget site selection in Mong Kok, Hong Kong. The reporting core is approximately 0.25 km² (snapped extent 501.5 × 499.0 m; 250,248.5 m²).

The native 0.5 m CEDD 2020 LiDAR DSM is the high-resolution reference. Coarser surfaces at 1 m, 5 m and 30 m are valid-only block means of that DSM. Comparisons are therefore resolution and representation differences relative to the 0.5 m surface.

## Status

The Mong Kok pilot is complete in this repository. Raster preparation, quality-assurance checks, SVF, June and December shade, and a held-out targeted-upgrade test have been run. Tabular results are in [`tables/`](tables/). Vector and PDF figures are in [`figures/`](figures/). Large raw CEDD LiDAR ZIP archives and derived GeoTIFFs are gitignored and are not stored in this public tree.

Raster quality assurance: **PASS**. DSM ≥ DTM − 0.3 m for **99.995205%** of jointly valid core pixels (acceptance requires more than 99%). **48** core pixels lie below −0.3 m. See [`docs/RASTER_QA.md`](docs/RASTER_QA.md) and [`reports/raster_qa.json`](reports/raster_qa.json).

## What the pilot tests

1. **Elevation representation.** How block-mean coarsening changes DSM heights on the full core and at 15 surface-diagnostic (A) and 15 footway (B) checkpoints.
2. **Sky view factor.** How those surfaces change SVF at the 15 B checkpoints, under a surface scenario (S) and a fixed-height pedestrian scenario (F; observer at DTM + 1.5 m).
3. **Street-level shade.** How coarsening changes June and December sunlit fractions (UMEP Daily Shadow Pattern; 09:00–17:00; 30-minute steps) and the ranking of the most shaded checkpoints.
4. **Fixed-budget site selection.** Whether a morphology-only rule can choose 5 m blocks for a 0.5 m upgrade, at equal area, and improve held-out shade decisions.

Checkpoints were purposively selected (five points in each A class: low, roof, edge; five in each B class: open, narrow, contrast). They are diagnostic locations chosen for class coverage.

## Key outputs

Every figure below is taken from the committed tables. Displayed values are rounded; the CSV files retain full precision.

### DSM elevation error (`tables/table_1_dsm_errors.csv`)

Full-core error is the coarsened DSM minus the native 0.5 m reference, after repeating the coarse map onto native 0.5 m support (`n` = 1,000,994 pixels).

| Resolution | MAE (m) | RMSE (m) |
|---|---:|---:|
| 1 m | 1.46 | 4.98 |
| 5 m | 5.09 | 10.87 |
| 30 m | 16.72 | 24.35 |

At the 15 B footway checkpoints, mean bias is **+1.84 m** at 1 m, **+15.05 m** at 5 m and **+21.97 m** at 30 m. At the five A roof checkpoints, 30 m bias is **−39.04 m**. Native-resolution error is zero by construction.

### Sky view factor (`tables/table_2_svf.csv`, `tables/table_3_svf_screening.csv`)

S uses all 15 B points. F excludes points buried in the coarser surface (F *n* = 12 at 1 m, 4 at 5 m, and 0 at 30 m).

| Scenario | Resolution | \|ΔSVF\| > 0.05 | Max \|ΔSVF\| | Spearman ρ with 0.5 m |
|---|---|---:|---:|---:|
| S | 1 m | 5/15 | 0.198 | 0.786 |
| S | 5 m | 13/15 | 0.704 | −0.114 |
| S | 30 m | 15/15 | 0.86 | 0.121 |
| F | 1 m | 0/12 | 0.038 | 0.972 |
| F | 5 m | 2/4 | 0.067 | 1.0 |
| F | 30 m | undefined | undefined | undefined |

For S, the three lowest-SVF 0.5 m points are retained as 2/3 at 1 m and 1/3 at 5 m and 30 m.

### Street-level shade (`tables/shade_metrics.csv`, `tables/regret_existing.csv`)

June, policy `all_points`, point sampling, 09:00–17:00. Domain mean sunlit fraction on the 0.5 m reference is **0.536**. Coarsening raises that mean by **7.12%** at 1 m, **24.58%** at 5 m and **77.75%** at 30 m. Spearman ρ of checkpoint sunlit fraction against the 0.5 m reference is **0.886**, **0.273** and **0.187**. The five most shaded checkpoints overlap the reference set by **4/5**, **2/5** and **1/5**. June most-shaded selection regret is **15.3%**, **27.8%** and **36.1%**.

### Fixed-budget upgrade (`tables/hybrid_fair_ci.csv`; record in [`docs/heldout_upgrade_test_record.md`](docs/heldout_upgrade_test_record.md))

On 200 held-out outdoor cells, policy `all_points`, the 20% morphology upgrade has most-shaded regret **1.6%** (95% interval 0.3–3.7), against **4.3%** (2.1–8.6) with no upgrade. Under the stricter non-overlapping-interval rule recorded after the results were inspected, no upgrade share passes. The paired comparison is reported as a direction of improvement only.

## Limitations

- The 15 B checkpoints were purposively selected.
- The pilot covers one district (Mong Kok).
- Inputs are 2.5D DSMs, with one surface height per plan cell.
- The 0.5 m DSM is a high-resolution reference rather than ground truth.
- This pilot does not model Tmrt or UTCI, and it does not estimate intervention benefit.

## Repository structure

| Path | Contents |
|---|---|
| `scripts/prepare_cedd_rasters.py` | Mosaic, clip and QA of the CEDD DSM/DTM tiles |
| `docs/RASTER_QA.md`, `reports/raster_qa.json` | Raster quality-assurance reports |
| `src/`, `notebooks/` | Resampling, pre-SVF setup, and the SVF/shade pilot notebooks |
| `scripts/umep_shadow_headless.py` | Scripted UMEP Daily Shadow Pattern workflow |
| `scripts/shade_extract_metrics.py` | Shade metrics at the B checkpoints |
| `scripts/fair_upgrade_test.py` | Held-out targeted-upgrade test |
| `tables/` | Pilot result tables |
| `figures/` | PDF and SVG figures |
| `data/verification/` | Checkpoint, SVF and provenance records |
| `config/` | Study-area, domain and run protocols |

## Reproduction

Large raw CEDD LiDAR ZIP files are gitignored. Obtain the 18 archives listed in [`data/raw/cedd/SHA256SUMS.txt`](data/raw/cedd/SHA256SUMS.txt) from the CEDD/CSDI sources below, then extract each GeoTIFF to `data/raw/cedd/extracted/{dsm,dtm}/<tile>/`.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-svf.txt
.venv/bin/python scripts/prepare_cedd_rasters.py
```

The raster script exits 0 when acceptance checks pass. It never writes to `data/raw`.

Notebook records:

- [`notebooks/01_dem_resample_compare.ipynb`](notebooks/01_dem_resample_compare.ipynb) — elevation comparison
- [`notebooks/02_pre_svf_setup.ipynb`](notebooks/02_pre_svf_setup.ipynb) — analysis domain and observers
- [`notebooks/03_svf_S_F.ipynb`](notebooks/03_svf_S_F.ipynb) — SVF scenarios S and F

The SVF engine uses a separate environment described in [`docs/svf_methods.md`](docs/svf_methods.md) and [`requirements-svf-engine.txt`](requirements-svf-engine.txt). Rebuild saved SVF notebook outputs with:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/run_svf_notebook.py
```

Shade protocol: [`config/shade_run_config.json`](config/shade_run_config.json) (21 June 2026, UTC+8, 09:00–17:00). A December variant is in [`config/shade_run_config_dec.json`](config/shade_run_config_dec.json). After local DSMs exist:

```bash
.venv/bin/python scripts/umep_shadow_headless.py --validate 5m
.venv/bin/python scripts/shade_extract_metrics.py --selftest
.venv/bin/python scripts/shade_extract_metrics.py
```

Held-out upgrade commands are in [`docs/heldout_upgrade_test_record.md`](docs/heldout_upgrade_test_record.md). Public verification provenance is in [`data/verification/PUBLIC_EXPORT_PROVENANCE.md`](data/verification/PUBLIC_EXPORT_PROVENANCE.md).

## Study area and data

Site: Mong Kok, Hong Kong. Analysis CRS: EPSG:2326. Authoritative projected envelopes are in [`config/study_area.json`](config/study_area.json). Approximate WGS84 boxes:

- Acquisition area, about 1 km × 1 km: `[114.16464, 22.31480, 114.17436, 22.32380]`
- Core analysis area, about 500 m × 500 m: `[114.16707, 22.31705, 114.17193, 22.32155]`

The SVF domain uses a requested 240 m buffer around the core (`config/domain_spec.json`). Buffer diagnostics are in [`data/verification/svf_buffer_convergence.csv`](data/verification/svf_buffer_convergence.csv) and [`docs/svf_methods.md`](docs/svf_methods.md).

Sources:

- CEDD LiDAR: https://www.ginfo.cedd.gov.hk/geoopendata/eng/LIDAR.aspx
- CEDD Spatial Data Portal: https://sdportal.cedd.gov.hk/
- LandsD open geospatial data: https://www.landsd.gov.hk/en/spatial-data/open-data.html
- CSDI Portal: https://portal.csdi.gov.hk/

Source data retain the providers’ terms. See [`data/README.md`](data/README.md).

## Licence

Code and documentation in this repository are released under the MIT Licence. See [`LICENSE`](LICENSE).
