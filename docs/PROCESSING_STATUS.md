# Processing status: Mong Kok pilot complete

The CEDD 2020 DSM/DTM rasters for the Mong Kok pilot have been prepared, checked and used for the SVF, shade and targeted-upgrade analyses recorded in this repository.

## Completed work

- Nine DSM and nine DTM tiles covering the Mong Kok acquisition area were mosaicked and clipped.
- Raster quality assurance passed. See [RASTER_QA.md](RASTER_QA.md) and [`reports/raster_qa.json`](../reports/raster_qa.json).
- DSM surfaces at 0.5 m, 1 m, 5 m and 30 m were used for SVF, June and December shade, and the held-out targeted-upgrade test.
- Tabular results are in [`tables/`](../tables/). Methods are in [`svf_methods.md`](svf_methods.md), [`pre_svf_setup.md`](pre_svf_setup.md) and [`heldout_upgrade_test_record.md`](heldout_upgrade_test_record.md).

## Local data

Raw CEDD ZIP archives and derived GeoTIFFs are gitignored. They are required only to rerun raster preparation. Place extracted source GeoTIFFs under `data/raw/cedd/extracted/{dsm,dtm}/<tile>/`, then run:

```bash
.venv/bin/python scripts/prepare_cedd_rasters.py
```

Checksums for the original ZIP archives are in [`data/raw/cedd/SHA256SUMS.txt`](../data/raw/cedd/SHA256SUMS.txt). Download notes are in [`data/raw/cedd/DOWNLOAD_RECORD.md`](../data/raw/cedd/DOWNLOAD_RECORD.md).

## Current machine-readable status

[`reports/current_status.json`](../reports/current_status.json) records that the Mong Kok pilot analyses in this repository are complete.
