# Topic A: elevation and 3D geometry effects on sky view factor

## Research question

How do elevation-grid resolution and 3D city-model geometry or
level-of-detail differences affect sky view factor (SVF), and potentially shade?

SVF describes how much of the sky is visible from a location.
Buildings, terrain and vegetation can obstruct that view.

## Status

Round 3 data are prepared: local CEDD 2020 DSM/DTM mosaics, acquisition/core
clips, nDSM and small samples have been generated. All acceptance checks pass.
DSM ≥ DTM − 0.3 m for **99.99520%** of valid core pixels (required >99%).
There are **48 core pixels below −0.3 m**, mapped in the QA figure. Strict
DSM ≥ DTM and the full negative-difference distribution are reported without
being acceptance gates. nDSM negatives alone are clamped to zero and counted.
A Mong Kok pilot has calculated sky view factor (SVF) and shade metrics from
the prepared DSM resolutions (0.5 m, 1 m, 5 m and 30 m). Tabular results are in
[`tables/`](tables/), including `table_1_dsm_errors.csv`, `table_2_svf.csv`,
`table_3_svf_screening.csv`, `svf_metrics_ci.csv` and the shade metric tables.
Pilot figures are kept locally as PNG and may be inspected as PDF or SVG under
`figures/`. Raw rasters remain local under the publishing safeguard.

Reproduce rasters, reports and the figure with one command from this repo:

```bash
.venv/bin/python scripts/prepare_cedd_rasters.py
```

The command exits 0 if acceptance checks pass, or 1 on failure. See
[raster QA](docs/RASTER_QA.md), [machine-readable QA](reports/raster_qa.json)
and [overview figure](figures/qa_overview.png).

For a fresh checkout, place the 18 extracted source GeoTIFFs under
`data/raw/cedd/extracted/{dsm,dtm}/<tile>/`, then create the environment:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-svf.txt
```

Raw data, processed rasters and sample TIFFs stay local under the publishing
safeguard that excludes all ZIP and TIFF files. The script never writes to
`data/raw`; it verifies source TIFF SHA-256 hashes before and after processing.

### Analysis records (added 30 Oct 2026)

- [Held-out targeted-upgrade test record](docs/heldout_upgrade_test_record.md): question, provenance with sha256, selection rule, metrics, post-hoc pass rule, results, deviations, limitations and reproduction commands; local raster/mask hashes in `docs/heldout_upgrade_test_manifest.sha256`.
- [Figure 2 (pilot) provenance](figures/figure2/README.md): script, data table and outputs, built 29 Oct 2026 on a separate workstation from `tables/*.csv`.

## Pilot outputs

The Mong Kok pilot reports DSM elevation error, SVF change and shade metrics
at four input resolutions, with a held-out targeted-upgrade test record in
[`docs/heldout_upgrade_test_record.md`](docs/heldout_upgrade_test_record.md)
and figure provenance in [`figures/figure2/README.md`](figures/figure2/README.md).
Vector and PDF figures are under `figures/`; PNG exports remain local.

## Proposed study area

Mong Kok, Hong Kong.

Coordinate system: WGS84, EPSG:4326.
Bounding-box order: [west longitude, south latitude, east longitude, north latitude].

Acquisition area, approximately 1 km × 1 km:

[114.16464, 22.31480, 114.17436, 22.32380]

Core analysis area, approximately 500 m × 500 m:

[114.16707, 22.31705, 114.17193, 22.32155]

These geographic rectangles record the original approximate selection.
The authoritative EPSG:2326 envelopes are in `config/study_area.json`;
processing snaps them outward to native pixel edges (see the QA report).
The surrounding acquisition area supplies context for buildings outside the core.
The final SVF buffer distance will require checking.

## Proposed data

- CEDD LiDAR-derived DSM: candidate surface reference
- DTM / terrain: ground elevations
- LandsD 3D-BIT00: candidate building geometry and terrain
- Optional coarse elevation product for comparison

Native resolution, survey dates, coordinate systems, vertical datums,
geometry classes and licences must be verified before analysis.

## Planned tools

Python, Jupyter, pandas, matplotlib, rasterio/GDAL and QGIS/UMEP.
The raster-preparation Python environment is installed in `.venv/`.

## Data sources

- CEDD LiDAR information:
  https://www.ginfo.cedd.gov.hk/geoopendata/eng/LIDAR.aspx
- CEDD Spatial Data Portal:
  https://sdportal.cedd.gov.hk/
- LandsD open geospatial data:
  https://www.landsd.gov.hk/en/spatial-data/open-data.html
- CSDI Portal:
  https://portal.csdi.gov.hk/
- 3D Spatial Data API documentation:
  https://portal.csdi.gov.hk/csdi-webpage/apidoc/3d-spatial-data-api

## Project folders

- data/raw/: original downloads, stored locally
- data/processed/: derived datasets, stored locally
- data/sample/: small examples only if redistribution is permitted
- notebooks/: analysis notebooks
- figures/: exported figures

See data/README.md for acquisition status and licence notes.

## Method notes

A terrain-only elevation model omits the buildings needed for street-canyon SVF.

A DSM includes above-ground surfaces such as roofs and vegetation.
A DTM represents terrain, subject to the provider's product definition.

Resampling one DSM tests resolution sensitivity.
Comparing separate products may also introduce differences in survey date,
vegetation, geometry and processing.

Upsampling a coarse raster does not restore missing fine detail.
The reference DSM is not error-free ground truth.

## Rerunning the shade pipeline

Protocol: `config/shade_run_config.json` (UMEP Daily Shadow Pattern, 21 Jun 2026,
UTC+8, no DST, 30-min steps, window 09:00–17:00 inclusive = 17 steps,
surface DSM only: no vegetation, no wall shadows). Value convention: 1 = sunlit, 0 = shade.
A December variant is in `config/shade_run_config_dec.json`.

Inputs: `data/processed/pre_svf/dsm_{0p5m,1m,5m,30m}.tif` and
`data/verification/observers_pre_svf.csv`. These DSMs are written by `src/pre_svf.py`,
which calls `block_mean` from `src/p5_block_mean.py` (valid-only block mean of the
0.5 m CEDD DSM). Raw data and DSMs are read-only.

1. Shade rasters. The original runs used the QGIS GUI and sit in
   `data/processed/shade/{tag}/` (`Shadow_YYYYMMDD_HHMM_LST.tif`,
   `shadow_fraction_on_YYYYMMDD.tif`). `scripts/umep_shadow_headless.py` runs UMEP's own,
   unchanged functions (parsed from the installed `processing_umep` plugin under
   `~/Library/Application Support/QGIS`) without opening QGIS.
   Check it still reproduces the GUI bit for bit (exit 0 = all steps identical;
   writes only to a temp folder):

       .venv/bin/python scripts/umep_shadow_headless.py --validate 5m

   Repeat for `0p5m`, `1m` and `30m`. To run a new DSM, write to a new folder,
   not over the GUI outputs:

       .venv/bin/python scripts/umep_shadow_headless.py --dsm IN.tif --out DIR --date 2026-06-21

2. Metrics. Sample the 15 B points and score each resolution against 0.5 m:

       .venv/bin/python scripts/shade_extract_metrics.py --selftest   # synthetic, temp dir only
       .venv/bin/python scripts/shade_extract_metrics.py              # --source auto

   `--source auto` prefers the per-step rasters filtered to 09:00–17:00; the UMEP daily
   fraction (`--source fraction`) averages all daylight steps and is labelled
   `window=daylight_all`. Outputs: `tables/shade_points.csv`, `tables/shade_metrics.csv`,
   `figures/shade/`. Optional flags: `--v2` (relocated points + bootstrap CIs, `*_v2`
   tables), `--hybrid` (`tables/hybrid_metrics.csv`), `--regret-existing`; use
   `--config config/shade_run_config_dec.json` for December (existing outputs: `tables/shade_dec_points.csv`, `tables/shade_dec_metrics.csv`).

## Reproducing the prepared analyses

Review the mapped 48 core outliers before interpreting local height differences.

Raster preparation (requires the local source GeoTIFFs; raw rasters stay untracked):

```bash
.venv/bin/python scripts/prepare_cedd_rasters.py
```

Elevation comparison, pre-SVF setup and the SVF/shade pilot are in
`notebooks/01_dem_resample_compare.ipynb`, `notebooks/02_pre_svf_setup.ipynb` and
`notebooks/03_svf_S_F.ipynb`. Rebuild the saved SVF notebook outputs with
`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/run_svf_notebook.py`.
Tabular pilot outputs are under [`tables/`](tables/). Vector and PDF figures are
under `figures/`. Shade extraction is documented above; the held-out upgrade
record is [`docs/heldout_upgrade_test_record.md`](docs/heldout_upgrade_test_record.md).
How the published verification files relate to the frozen private originals is
recorded in [`data/verification/PUBLIC_EXPORT_PROVENANCE.md`](data/verification/PUBLIC_EXPORT_PROVENANCE.md).

## Data licensing

Source data retain their providers' terms.
Check redistribution permission before publishing any data sample.
