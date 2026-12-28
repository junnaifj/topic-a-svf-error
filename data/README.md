# Data folder

This folder documents the Mong Kok pilot inputs. Large raw archives and derived rasters stay local and are excluded from Git.

## Status

| Layer | Status | Resolution | Survey | Notes |
|---|---|---|---|---|
| CEDD DSM 2020 | Used in the completed pilot; ZIP/TIFF files gitignored | 0.5 m | 2019–2020 helicopter LiDAR | EPSG:2326; see `raw/cedd/DOWNLOAD_RECORD.md` |
| CEDD DTM 2020 | Used in the completed pilot; ZIP/TIFF files gitignored | 0.5 m | 2019–2020 helicopter LiDAR | Same tile set as DSM |
| LandsD 3D-BIT00 | Not used in this DSM-resolution pilot | — | — | Probe record only; see `raw/landsd/DOWNLOAD_RECORD.md` |

Tile names: `11NW14C`, `11NW14D`, `11NW15C`, `11NW19A`, `11NW19B`, `11NW19C`, `11NW19D`, `11NW20A`, `11NW20C`.

## Local files

Original CEDD ZIP archives and extracted GeoTIFFs must not be committed. Indexes, download records and SHA-256 lists are in `raw/cedd/`. Place local copies as follows:

```text
data/raw/cedd/dsm/*.zip
data/raw/cedd/dtm/*.zip
data/raw/cedd/extracted/dsm/<tile>/*.tif
data/raw/cedd/extracted/dtm/<tile>/*.tif
```

Derived mosaics, clips and analysis rasters are written under `data/processed/` and are also gitignored.

## Layout

```text
data/
  acquisition_log.csv
  README.md
  raw/
    cedd/          # DOWNLOAD_RECORD, SHA256SUMS, indexes; local ZIPs and extracts
    landsd/        # DOWNLOAD_RECORD and tileset probe JSON
  processed/       # derived rasters, local only
  sample/          # small local samples, gitignored
  verification/    # published checkpoint and SVF verification files
```

Source data remain under the providers’ terms. Check redistribution permission before publishing any sample raster.
