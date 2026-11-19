# Figure 2 (pilot), Draft v1: provenance

Figure 2 of *RP Skeleton v0* (Mong Kok pilot: shade lost to coarsening, street ranking, street selection, fair targeted-upgrade test) and the matching figure on the *Topic A - Pilot Figure* page.

## Origin
- The figure was first built on 29 Oct 2026 (files dated 20:52 +0800) on a separate Linux workstation ("the box" below), not on this Mac. That run used read-only copies of six repository tables. The workstation copy held `make_figure2_v1.py`, `data/` and `out/` (a local working directory, not in this repository).
- The figure was added to this repository on 30 Oct 2026. `scripts/make_figure2_pilot_v1.py` is the box script with two changes only: (i) the input and output paths now point to `tables/` and `figures/figure2/`; (ii) a provenance line has been added to the docstring. The plotting code is unchanged.
  - Box script sha256: `ff00588808b79659ba4bbe084858553a13991f0f033965d268cf890f59b580cc`.
  - Repo script sha256 (frozen private original): `d89be2ef06f318766e9313b305d18a4db8a353df399baf0aa17da2de6b47037f`.
  - Repo script sha256 (this public export, docstring only: unpublished git identifiers removed): `cf8067999f9a51287f9d759d6469312972bded625089e4bb877239a14332abe0`.

## Inputs (repository tables; the box copies were byte-identical)
| Table | Provenance note | sha256 |
|---|---|---|
| tables/hybrid_fair_metrics.csv | local pre-publication revision (not part of public Git history) | 77841606155da114fc210bf5ecc703deaa6e429ffb40d4297ec9a149044a7a17 |
| tables/hybrid_metrics.csv | local pre-publication revision (not part of public Git history) | bf659964622495c87f36fd4d3555b2e6eba54d6e63d350b6bb53da49c89345be |
| tables/regret_existing.csv | local pre-publication revision (not part of public Git history) | d67e83cd003f9308174db10ff1195dbf294685d368a30a3fa674ddf0278a05a0 |
| tables/shade_dec_metrics.csv | local pre-publication revision (not part of public Git history) | f4ababadef50cf4b1939d7a046e5c22285abbd35a3605ad9503f3b7ab7e286fa |
| tables/shade_metrics_v2.csv | local pre-publication revision (not part of public Git history) | de648fe0f6815d18b897504ff5a4ae4f0c8e66ec74e5481d269c826cb6dca2a2 |
| tables/svf_metrics_ci.csv | local pre-publication revision (not part of public Git history) | 1f88a1282c41a7b8a339511dc976b9654c34a852c16faf51c6c377424d1ef4e8 |

The figure reads no raster, LiDAR or Street View data.

## Files
- `box_original_2026-10-29/`: the files exactly as they were produced on the box on 29 Oct 2026.
  - figure2_pilot_v1.png: `f6c1e427051bdc41d8d16d7b42dd0d0d8145dc7554081d4872b418ea7d6241b5`.
  - figure2_pilot_v1.pdf: `c52470f802ea6ed7e797019f6b7fa1cf90a65ffe1a7ad191ce2dd27dc215b4f4`.
  - figure2_pilot_v1_data.csv (43 rows): `1c0a235bb277ed7fce6ea3469c97827ece554800f219f286e884299fcd8ee7ec`.
  - The box SVG (`ffffdab33557ecb0648168e5fed03b3cf0d448947927820bd9ddc0d3e00aac8a`) was not copied, because the repository SVG supersedes it.
- `figure2_pilot_v1.{png,pdf,svg}` and `figure2_pilot_v1_data.csv`: regenerated on 30 Oct 2026 in this repository's `.venv` (Python 3.12.14, matplotlib 3.10.9, numpy 2.3.5, pandas 2.2.3).
- The box environment checked on 30 Oct 2026 was Python 3.13.5, matplotlib 3.11.2, numpy 2.5.4 and pandas 3.0.6. The interpreter used on 29 Oct was not logged.

## Reproduction check (30 Oct 2026)
```
.venv/bin/python scripts/make_figure2_pilot_v1.py   # prints "saved 43 rows"
```
- **Data table.** The regenerated table has the same 43 rows, columns and text fields as the box original. The largest numeric difference is 7.1e-15. The only textual difference is the last printed digit of one float (row 37: 41.666666666666664 vs 41.66666666666666), which comes from the different numpy/pandas versions.
- **PNG.** Both PNGs are 1889 × 1653 px. All data marks, lines and intervals coincide. About 5% of pixels differ, and all of them lie in text glyphs (font rasterisation differs between matplotlib 3.10.9 and 3.11.2). Because of this, the files are not byte-identical.
- The Figure 2 image embedded in Notion (RP Skeleton v0, file name `image.png`) was inserted by hand. It has not been compared byte-wise with these files.

## Related: Figure 3b (provenance only, not recreated)
- `figures/pilot_fig3b_line_charts_v4.png` was last changed in a local pre-publication revision (not part of public Git history) on 28 Oct 2026. That revision recorded that the existing 2x2 line charts were kept as-is. The PNG remains local and is not in this public export.
- No repository script writes this PNG. `scripts/make_pilot_figure_v4.py` declares the stem `pilot_fig3b_line_charts_v4`, but a later local pre-publication revision (not part of public Git history) replaced its output with a PNG that differs from `pilot_fig3b_line_charts_v4.pdf`.
