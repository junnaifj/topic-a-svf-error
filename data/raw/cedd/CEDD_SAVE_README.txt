CEDD 2020 LiDAR DSM/DTM tiles for the Mong Kok pilot

Keep original ZIP archives and extracted GeoTIFFs local. Do not commit them.

Place files as follows, relative to the repository root:

  data/raw/cedd/dsm/          DSM ZIP archives
  data/raw/cedd/dtm/          DTM ZIP archives
  data/raw/cedd/extracted/dsm/<stem>/
  data/raw/cedd/extracted/dtm/<stem>/

Checksums: data/raw/cedd/SHA256SUMS.txt

Filenames must match SHA256SUMS exactly, for example:
  11NW14C(e834n820,e835n821).zip

Verify from data/raw/cedd/:
  shasum -a 256 -c SHA256SUMS.txt
