# Desktop imagery verification of the frozen P5 checkpoints

This is a review register for the existing A15 surface diagnostics and B15 LandsD footway candidates. Decisions are evidence annotations only: no point has been moved, added to the frozen set, replaced or removed from the notebook. The notebook and original raster/snapshot files were not edited, and P5 resampling/statistical analysis was not rerun.

The first-pass checkpoint review was an automated first-pass imagery review (sources and capture dates recorded). That first pass is not a human or applicant authorship claim, and it is not field verification. Imagery dates do not all match the 2020 DSM.

**Final adjudication, 2026-10-26:** all 15 B points are kept under the user-specified LiDAR point-height and exact-point cover rule. A has 6 confirmed labels and 9 retained DSM-rule labels with imagery pending. Original imagery judgements remain in `decision` and the imagery fields; use `final_decision` for the frozen v2 point set. Only five points received Junnai's reported second check; keeping the other B points under this rule does not mean their previously ambiguous imagery has been independently resolved.

P5 v2 point set frozen as final; no replacements; replacement_candidates.csv retained as unused reserves.

## Files and coordinate provenance

- `checkpoints_verification.csv`: UTF-8, 30 data rows and 24 columns. The private frozen original has 25 columns; this public export omits the `checked_by` identity field. The remaining columns are the original first-pass review fields (including `check_datetime_HKT`, the timestamp of the automated first-pass imagery review) plus `nDSM_pt_m`, `max_nDSM_1m_m`, `second_check` and `final_decision`, in the original Section 8 order. See [PUBLIC_EXPORT_PROVENANCE.md](PUBLIC_EXPORT_PROVENANCE.md).
- `screenshots/`: 64 local PNG captures. The directory is gitignored; no image is included in either commit. The red aerial pin tip marks the original WGS84 coordinate. Street-level position descriptions are in each CSV reason.
- `replacement_candidates.csv`: two historical, unused reserves for B_open_03, both still `needs_verification`. B_open_03 is now kept; these reserves are not needed, have not been imagery-checked and are not in the frozen point set.
- `replacement_gate_check.json`: frozen-input checks, expected/observed pool sizes, all 30 selected-coordinate comparisons, reserve order and non-execution flags.
- [Standalone reserve script](../../scripts/replacement_candidates.py): the separately approved screening/selection reproduction and reserve proposals. It does not execute notebook cells or rerun resampling.

Coordinate source: saved [notebook Section 8](../../notebooks/01_dem_resample_compare.ipynb), without running the notebook. EPSG:2326 x/y are copied as published (A: 2 decimal places; B: 3 decimal places), and WGS84 longitude/latitude retain 7 decimal places. Route IDs and classes are copied unchanged. Exact diff checks refer to that published precision, not unavailable extra precision in the printed table.

## First-review method and sources

1. Hash the notebook, existing tracked reference files, raw/processed files and the four Section 14 raster inputs before review. Parse only the saved Section 8 output for the point manifest. No point resampling values or Δz results are used to make imagery decisions.
2. Open each coordinate in Google Maps aerial/3D view, retain its red marker and inspect the exact surface or frontage. For B, also inspect a street-level panorama and compare fixed landmarks such as a crossing, MTR entrance, gate or shop frontage.
3. Inspect the actual panorama and its footer **Image capture** date. An automatically selected indoor/contributed panorama, even one geotagged nearby, is not evidence that the outdoor point is indoors. Reject off-target views and retain their screenshots as an audit of the attempt.
4. Where a usable, locatable official panorama was obtained, inspect the date selector and prefer a 2020 capture. B_open_03 had no 2020 date in the inspected list, so October 2019 and February 2021 were reviewed on either side, with December 2025 as the latest offered view. For unresolved positions or contributed panoramas without a useful history, do not claim a 2020/latest comparison: the scene-change field stays unknown.
5. Assign only the decisions supported by the viewed imagery. Approximately 3 m is an operational visual-localisation tolerance, not an independently measured positional accuracy. Missing/blurred/blocked evidence or unresolved cover/ground boundaries results in pending.
6. Record the URL, capture date, screenshot ID, reviewer and HKT check time. Aerial views did not show a capture date: `date not shown` is recorded throughout that column. Copyright/provider years and upload dates are not substituted for capture dates.

- [Google Maps / Street View](https://www.google.com/maps/): exact reviewed panorama and aerial URLs are stored per row and in the screenshot index below. Some direct coordinate requests selected irrelevant indoor or older contributed panoramas; those first-review rows were marked pending rather than falsely excluded; the original judgements are preserved in `decision`.
- [Open3Dhk](https://3d.map.gov.hk/), redirected to [the map viewer](https://3d.map.gov.hk/mapviewer/app/): the application remained blank apart from its heading in this session. No usable map or Streetscape 360 controls rendered. The local screenshot documents this access/rendering limitation; it does not establish absent imagery coverage for Hong Kong or any point.

For multiple street-level captures, URLs and dates in the CSV are separated by ` | ` in the same order. These include rejected/obstructed attempts where recorded. `screenshot_ids` uses `;`; use the index below to match each image to its source/date. A blank A-group route ID is not applicable, not a missing B route ID. Unknown semantic fields are explicit `unknown` values.

## Original imagery decision criteria (audit history)

| Group | Decision | Operational rule |
|---|---|---|
| B | keep | Clearly outdoor, walkable ground-level footway; no arcade, canopy, large signboard, footbridge, tree crown or other overhead cover at the point; not a road lane, stairs/ramp, podium deck or bridge. |
| B | exclude | At least one strict B criterion clearly fails at the original point; give the exact imagery reason. |
| B | pending | Missing/blurred/blocked imagery, inability to locate the original point within about 3 m, or conflicting/ambiguous evidence. A nearby roof, stair or indoor panorama is insufficient by itself to exclude the point. |
| A roof | confirmed / label_doubtful / pending | Flat main-roof interior, excluding rooftop structures, roof edges and gaps; confirm only when visible, use doubtful for a visible label concern, and pending for unresolved evidence. |
| A low | confirmed / label_doubtful / pending | Exposed ground-level surface. This may be a carriageway surface: A diagnostics are not pedestrian observers. |
| A edge | confirmed / label_doubtful / pending | On or immediately next to a visible height boundary. No elevation is measured from the image. |

`walkable_outdoor`, `overhead_cover` and `not_road_or_deck` remain unknown for originally unresolved B positions. They have not been silently converted to positive imagery findings: final adjudication uses the explicit later rule below. They are also unknown/not assessed for A labels. A `scene_changed_since_2020=y` means an observed change in the reviewed near-2020/latest context, such as hoarding, planting or shop-front signs; it does not by itself establish a structural height change at the receptor. `unknown` is not evidence of no change.

## Original imagery decision counts (audit history)

| Group | confirmed / keep | label_doubtful / exclude | pending | Total |
|---|---:|---:|---:|---:|
| A | 5 confirmed | 1 label_doubtful | 9 | 15 |
| B | 2 keep | 1 exclude | 12 | 15 |

The first review excluded B_open_03 because it interpreted the east-side Nathan Road point as beneath the projecting Hang Seng Bank/adjacent-shop canopy. That exact-point interpretation is disputed by Junnai's second check and is superseded by the final keep decision below. The first review left B_contrast_03 pending because its initial automatic panorama was indoors at another location and its later official view was bus-obstructed. It labelled A_roof_04 doubtful because the aerial pin appeared on a small rooftop element inside a larger parapet. These original reasons are retained for audit, not presented as the current final decisions.

## LiDAR cover test and final adjudication (2026-10-26)

### Inputs, calculation and interpretation

Read-only inputs are `data/processed/cedd2020_dsm_core_0p5m.tif` and `data/processed/cedd2020_dtm_core_0p5m.tif`: CEDD 2020, EPSG:2326, 0.5 m pixels, identical 998 × 1003 grid and transform. Existing CSV EPSG:2326 coordinates identify the containing pixel using `rasterio.DatasetReader.index(x, y)`; coordinates are not snapped, moved or interpolated. DSM and DTM are converted separately to float64 before subtraction.

For the point pixel (row i, column j):

`nDSM_pt_m = DSM[i,j] - DTM[i,j]`.

For its centred 5 × 5 pixel neighbourhood:

`max_nDSM_1m_m = max(DSM[i-2:i+3,j-2:j+3] - DTM[i-2:i+3,j-2:j+3])`.

This is the maximum of paired differences, **not** maximum DSM minus maximum DTM. The header's `1m` denotes a ±1 m offset of pixel centres in each axis, including diagonal positions; the complete 25-pixel footprint measures **2.5 × 2.5 m**. It is not a circular 1 m radius. All 30 windows contain 25 valid pixels and lie fully within the core. No NoData filling, resampling or negative clamping is performed; small negative DSM−DTM differences remain recorded. Calculation uses Python, rasterio and NumPy; CSV serialization uses the spreadsheet artifact tool.

The point value describes the represented surface height above the DTM at the receptor pixel. The window maximum indicates nearby height/cover-boundary sensitivity and is diagnostic only: **it is not the final keep threshold**. A low point value supports a low represented 2020 surface; it cannot independently establish public access, rule out every narrow/poorly represented overhead object, or resolve later imagery dates. This test does not compute SVF and does not use P5 resampling errors to choose points.

### Final rule and second-check provenance

- B: keep when `nDSM_pt_m < 0.5 m` and there is no established clear cover evidence at the exact point after adjudication. Originally unresolved nearby-cover evidence is not upgraded to a verified absence of cover. All 15 B points meet the point-height threshold.
- B_open_03: explicitly keep under the user instruction. Its 2020 point value is **0.152273 m** (rounded to 0.15 m); its window maximum is **10.826048 m**. Junnai reports an outdoor on-street point with no cover, disagreeing with the first-review canopy call. A canopy at the point's edge or a post-2020 canopy are possible explanations, not established facts or dated construction evidence. The original `decision=exclude` and `overhead_cover=canopy` remain historical audit fields; `final_decision=keep` records the resolution.
- A_roof_04: final `confirmed` following Junnai's report of no contrary evidence. Its original doubtful judgement remains visible; this second check is not a new roof-height measurement.
- Other originally pending A rows: final `DSM-rule label; imagery pending`. This retains their frozen DSM-based diagnostic class without claiming imagery confirmation. The five originally confirmed A labels remain confirmed.

The omitted `checked_by` field in the private frozen original identified the first-pass reviewer. That first pass was an automated first-pass imagery review; it must not be read as Junnai's or any other human identity. `check_datetime_HKT` remains as the timestamp of that automated first-pass review only.

Junnai supplied the following results in the task message on **2026-10-26**. That date is the second-check report date, **not an imagery capture date**. No new imagery URL, capture date or screenshot was supplied with these second-check results; existing first-review URLs/dates/screenshots are retained unchanged. This file records Junnai's user-reported second check for five points only. It does not claim that those five imagery checks were independently repeated or re-validated on that date, and it does not attribute the first-pass review to Junnai. The `second_check` field records that separate provenance. All other 25 rows say `not second-checked`.

| Point | Second check reported by Junnai, 2026-10-26 | Final decision |
|---|---|---|
| B_contrast_03 | Outdoor on-street, no cover | keep |
| B_open_01 | Outdoor on-street, no cover | keep |
| B_open_03 | Outdoor on-street, no cover; disagrees with first canopy call | keep |
| B_narrow_02 | Outdoor on-street, no cover | keep |
| A_roof_04 | No contrary evidence | confirmed |

### Final counts and freeze

| Group | Final category | Count |
|---|---|---:|
| B | keep | 15 |
| B | exclude | 0 |
| B | pending | 0 |
| A | confirmed | 6 |
| A | DSM-rule label; imagery pending | 9 |
| A | label_doubtful / pending (literal final categories) | 0 |
| All | Original, unmoved points | 30 |

Nine A imagery checks remain unresolved despite retention of their DSM-rule labels. The B freeze is an operational inclusion decision under the declared rule, not 15 independent imagery confirmations. No point, class, route or coordinate has changed. Historical reserve files and their gate log are unchanged and unused; the reserve-selection script was not run for this update.

### Update QA and reproducibility

| Check | Result |
|---|---|
| 30/30 original IDs, coordinates, groups, classes and route IDs match Section 8 | PASS |
| 30/30 paired point values and complete valid 5 × 5 windows | PASS |
| Window reads match an independent full-array indexing calculation | PASS |
| Every new numeric value is finite; all 15 B point values are < 0.5 m | PASS |
| Five second-check reports attributed to Junnai; no invented new imagery observations | PASS |
| Notebook, raw/processed rasters, snapshots, screenshots and reserves unchanged | PASS |
| Only verification CSV and README changed/staged; no images staged | PASS |

Source SHA256 values (unchanged from notebook Section 14):

```text
DSM core: 8878268e4829e751aa2ef72747ce613fc19eecbb2195f03385889c9d0dba899c
DTM core: 59da4f8a184e5f5d4080855172216214902c750676ce9929561a9d0d02238814
```

To check the two numeric columns without modifying any file, run this from the repository root with `.venv/bin/python` (the point set and final adjudication are not regenerated):

```python
import csv
import numpy as np
import rasterio
from rasterio.windows import Window

with rasterio.open('data/processed/cedd2020_dsm_core_0p5m.tif') as dsm, \
     rasterio.open('data/processed/cedd2020_dtm_core_0p5m.tif') as dtm, \
     open('data/verification/checkpoints_verification.csv', newline='') as f:
    assert dsm.crs.to_epsg() == dtm.crs.to_epsg() == 2326
    assert dsm.res == dtm.res == (0.5, 0.5)
    assert dsm.transform == dtm.transform and dsm.shape == dtm.shape
    for p in csv.DictReader(f):
        i, j = dsm.index(float(p['x_2326']), float(p['y_2326']))
        assert 2 <= i < dsm.height - 2 and 2 <= j < dsm.width - 2
        w = Window(j - 2, i - 2, 5, 5)
        h = (dsm.read(1, window=w, masked=True).astype(np.float64)
             - dtm.read(1, window=w, masked=True).astype(np.float64))
        assert h.shape == (5, 5) and h.count() == 25
        assert float(p['nDSM_pt_m']) == float(h[2, 2])
        assert float(p['max_nDSM_1m_m']) == float(h.max())
    print('All 30 native-grid point/window values match: PASS')
```

## Original five-point second-check prompts and links (audit history)

Junnai's second-check results for this sample are recorded above. The following table preserves the original prompts and first-review decisions, not current final decisions. This sample originally contained B_contrast_03, one keep, one exclude, another B and one A roof. Direct panorama links may open at a different heading; use the saved screenshots and aerial coordinate pin. A roof cannot be verified from a ground panorama: the A_roof_04 Street View link is supplemental only, and its aerial link is the actual roof-review source.

| Point | First-review decision | What to look at | Direct Street View |
|---|---|---|---|
| B_contrast_03 | pending | Find the original frontage position in the December 2020 view; check whether it can be located within about 3 m. The March 2024 view is bus-obstructed. | [Open panorama](https://www.google.com/maps/place/22%C2%B019'08.5%22N+114%C2%B010'06.0%22E/@22.3191753,114.1683408,7a,75y,173.95h,90t/data=!3m8!1e1!3m6!1sCjTN5jSI4aJWzad1Y-ry2w!2e0!5s20201201T000000!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3DCjTN5jSI4aJWzad1Y-ry2w%26yaw%3D173.95186526066624!7i16384!8i8192!4m4!3m3!8m2!3d22.3190232!4d114.168343?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| B_open_01 | keep | Check the kerb-side corner west of MTR D1, outside the entrance/bank canopy, against the original aerial pin. | [Open panorama](https://www.google.com/maps/place/22%C2%B019'09.9%22N+114%C2%B010'10.2%22E/@22.3192359,114.1695527,7a,75y,90t/data=!3m8!1e1!3m6!1s1O2g5ZiEyfWcpkPNWAgEtA!2e0!5s20251201T000000!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3D1O2g5ZiEyfWcpkPNWAgEtA%26yaw%3D0!7i16384!8i8192!4m4!3m3!8m2!3d22.3194153!4d114.169502?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| B_open_03 | exclude | Check the projecting Hang Seng Bank canopy over the east-side Nathan Road pavement; do not judge by the resampling results. | [Open panorama](https://www.google.com/maps/@22.3173756,114.1698213,8a,75y,90h,90t/data=!3m8!1e1!3m6!1sa6wGEgMx8IOgYet-znhtEw!2e0!5s20210201T000000!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3Da6wGEgMx8IOgYet-znhtEw%26yaw%3D90!7i16384!8i8192?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| B_narrow_02 | pending | Locate the original southern Fife Street frontage relative to scaffolding in 2020 and the stall in 2025; resolve the cover boundary. | [Open panorama](https://www.google.com/maps/@22.3200786,114.1681034,8a,75y,180h,90t/data=!3m8!1e1!3m6!1sWM_2P2iOhrB6Ui8tyajigg!2e0!5s20201201T000000!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3DWM_2P2iOhrB6Ui8tyajigg%26yaw%3D180!7i16384!8i8192?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| A_roof_04 | label_doubtful | Use the aerial pin to inspect the small pale rooftop element inside the larger parapet; the linked ground panorama does not verify the roof. | [Open panorama](https://www.google.com/maps/@22.31971,114.168089,3a,90y,90t/data=!3m7!1e1!3m5!1sCIHM0ogKEICAgIDc5eGt5wE!2e10!6shttps:%2F%2Flh3.googleusercontent.com%2Fgpms-cs-s%2FAM4Q-U_6aCpR8EldHteZEuFysI5AbQV4XtYzhAy5Jyu0qDaVyTMPbXP49TBkfXRGS7rVmrLnhWt6Ryic8aM_JqUewXYUMUt12fh14LmUE--3g4BNowJn1NUM0lgMrYUq1s3p6UXhZ0V8%3Dw900-h600-k-no-pi0-ya0-ro0-fo100!7i7776!8i3888?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |

A_roof_04 roof evidence: [open the pinned aerial/3D view](https://www.google.com/maps/place/22%C2%B019'10.8%22N+114%C2%B010'05.4%22E/@22.319673,114.168156,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.319673!4d114.168156?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) (capture date not shown). The January 2017 auto-linked streetscape does not resolve the roof label.

## Historical unused replacement proposals and reproduction gate

These proposals pre-date the second-check adjudication. B_open_03 is now kept, so both reserves are unused and no replacement is authorised or applied. This section records the earlier procedure only; no candidate selection was rerun for the final freeze.

The user separately approved reconstruction of the frozen candidate pools in a standalone script, subject to an exact reproduction gate. The notebook itself was neither edited nor executed. Screening and deterministic selection source from code cells 13 and 14 (Section 7) is copied unchanged, with source hashes and byte-for-byte copy checks. The four embedded snapshots are decoded as data, and their SHA256 values are checked against Section 14 before screening.

| Gate | Expected | Observed | Result |
|---|---|---|---|
| A pools: low / roof / edge | 6169 / 529 / 12882 | 6169 / 529 / 12882 | PASS |
| B pools: open / narrow / contrast | 13 / 35 / 68 | 13 / 35 / 68 | PASS |
| Selected IDs, coordinates, classes and B route IDs | Original 30 | 30 exact matches at published Section 8 precision | PASS |
| Frozen snapshot hashes | Section 14 | 4 exact matches | PASS |
| Raster input hashes | Section 14 | 4 exact matches before and after the gate | PASS |

Only after this gate passes does the unchanged maximin selector continue within the excluded point’s class. All 14 original non-excluded B points, including pending points, remain spacing/route constraints. Earlier proposed reserves also constrain later proposals. Original selected coordinates are not re-used as reserves. The minimum spacing below is measured against retained B points **and earlier reserves**, with a unique route ID; the threshold is never relaxed. A/B cross-group spacing is not imposed, consistent with the original design.

| Excluded point | Rank | Candidate ID | Route ID | Minimum spacing (m) | Status |
|---|---:|---|---|---:|---|
| B_open_03 | 1 | B_open_route240006161_path0_chainage5 | 240006161 | 89.715 | needs_verification |
| B_open_03 | 2 | B_open_route240007810_path0_chainage5 | 240007810 | 53.996 | needs_verification |

Native DSM/DTM values and height proxies are read only for the copied original screening, as required to reproduce the pools. No additional reserve DSM-value table, Δz, resampling, candidate error statistics or SVF calculation is produced. Reserves are not imagery-checked, not approved replacements and not swapped into the point set.

Historical reproduction command, retained for audit only; it is not part of the frozen-v2 update and was not run for this update:

```bash
.venv/bin/python scripts/replacement_candidates.py
```

A gate mismatch raises an error and stops before proposing/exporting reserves; `replacement_gate_check.json` records the failure. Do not use an older reserve CSV after a failed gate.

## Original imagery-review acceptance checks (audit history)

| Requested check | Result | Evidence / limitation |
|---|---|---|
| 30/30 rows, no blank decision/reason | PASS | 30 unique original IDs, 15 A + 15 B; every decision/reason populated. |
| keep/exclude/confirmed have source URL, capture date or date not shown, and existing screenshot | PASS | All 8 such rows have viewed working sources and local screenshot evidence. All 30 rows have screenshots; unresolved sources are not treated as validation. |
| IDs and coordinates match Section 8 exactly | PASS | Exact string comparison for x/y and longitude/latitude at the original published precision; classes and route IDs also match. |
| Notebook, raster and snapshot content unchanged | PASS | All originally protected files except the authorised .gitignore edit remain byte-identical; Section 14 raster/snapshot hashes match. |
| Literal git-status-only condition | FAIL | Pre-existing untracked figures/learning_core_layers.png remains untouched and unstaged. It was present before this task; it was not deleted or hidden to manufacture a clean status. The separately approved reserve script/CSV/log are authorised additions. |
| Screenshots staged or committed | PASS | screenshots/ is ignored; explicit staging excludes every image and every TIFF/ZIP. |

The status exception is unrelated to imagery judgement or data integrity. No unrelated file was changed to remove it. The review commit contains only the verification CSV, this README and .gitignore; the subsequent reserve commit contains only the separate script, reserve CSV and gate log. Nothing is pushed.

## Screenshot source and date index

Images exist only in the local ignored `screenshots/` directory. For aerial images the red pin tip marks the frozen coordinates; the CSV reason describes what was and was not visible. A rejected panorama or blank-application screenshot documents an attempted source, not a verified point. Street-level scenes do not carry an invented pixel marker; localisation descriptions and the paired aerial pin provide the audit trail.

| Screenshot ID | Capture date | Review use | Source URL |
|---|---|---|---|
| `A_low_01_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'10.1%22N+114%C2%B010'10.6%22E/@22.3194744,114.1696119,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.3194744!4d114.1696119?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `A_low_02_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'02.6%22N+114%C2%B010'01.8%22E/@22.3173973,114.1671661,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.3173973!4d114.1671661?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `A_low_03_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'02.1%22N+114%C2%B010'17.6%22E/@22.3172349,114.1715531,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.3172349!4d114.1715531?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `A_low_04_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'17.3%22N+114%C2%B010'18.2%22E/@22.3214612,114.1717083,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.3214612!4d114.1717083?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `A_low_05_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'16.0%22N+114%C2%B010'02.1%22E/@22.3210998,114.1672435,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.3210998!4d114.1672435?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `A_roof_01_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'03.4%22N+114%C2%B010'10.0%22E/@22.3175961,114.1694567,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.3175961!4d114.1694567?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `A_roof_02_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'09.3%22N+114%C2%B010'17.6%22E/@22.3192578,114.1715531,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.3192578!4d114.1715531?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `A_roof_03_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'16.0%22N+114%C2%B010'09.8%22E/@22.321118,114.1693982,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.321118!4d114.1693982?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `A_roof_04_google_street_1.png` | Jan 2017 | supplemental Street View link only; not roof evidence | [Source](https://www.google.com/maps/@22.31971,114.168089,3a,90y,90t/data=!3m7!1e1!3m5!1sCIHM0ogKEICAgIDc5eGt5wE!2e10!6shttps:%2F%2Flh3.googleusercontent.com%2Fgpms-cs-s%2FAM4Q-U_6aCpR8EldHteZEuFysI5AbQV4XtYzhAy5Jyu0qDaVyTMPbXP49TBkfXRGS7rVmrLnhWt6Ryic8aM_JqUewXYUMUt12fh14LmUE--3g4BNowJn1NUM0lgMrYUq1s3p6UXhZ0V8%3Dw900-h600-k-no-pi0-ya0-ro0-fo100!7i7776!8i3888?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `A_roof_04_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'10.8%22N+114%C2%B010'05.4%22E/@22.319673,114.168156,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.319673!4d114.168156?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `A_roof_05_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'14.6%22N+114%C2%B010'14.4%22E/@22.3207207,114.1706601,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.3207207!4d114.1706601?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `A_edge_01_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'06.0%22N+114%C2%B010'05.6%22E/@22.3183185,114.1682143,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.3183185!4d114.1682143?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `A_edge_02_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'05.7%22N+114%C2%B010'14.5%22E/@22.3182463,114.170699,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.3182463!4d114.170699?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `A_edge_03_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'07.6%22N+114%C2%B010'01.8%22E/@22.3187699,114.167166,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.3187699!4d114.167166?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `A_edge_04_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'17.3%22N+114%C2%B010'05.9%22E/@22.3214611,114.1683111,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.3214611!4d114.1683111?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `A_edge_05_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'12.3%22N+114%C2%B010'01.8%22E/@22.3200884,114.1671659,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.3200884!4d114.1671659?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_open_01_google_street_1.png` | Mar 2024 | street-level review | [Source](https://www.google.com/maps/place/22%C2%B019'09.9%22N+114%C2%B010'10.2%22E/@22.319324,114.1695015,8a,60y,90t/data=!3m7!1e1!3m5!1sn45s7eNH54mbte4N63Ks0w!2e0!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3Dn45s7eNH54mbte4N63Ks0w%26yaw%3D0!7i16384!8i8192!4m4!3m3!8m2!3d22.3194153!4d114.169502?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_open_01_google_street_2.png` | Dec 2020 | street-level review | [Source](https://www.google.com/maps/place/22%C2%B019'09.9%22N+114%C2%B010'10.2%22E/@22.3193614,114.1695276,8a,75y,90t/data=!3m8!1e1!3m6!1sTaL-qH222oKFXpEox2W3VQ!2e0!5s20201201T000000!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3DTaL-qH222oKFXpEox2W3VQ%26yaw%3D0!7i16384!8i8192!4m4!3m3!8m2!3d22.3194153!4d114.169502?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_open_01_google_street_3.png` | Dec 2025 | street-level review | [Source](https://www.google.com/maps/place/22%C2%B019'09.9%22N+114%C2%B010'10.2%22E/@22.3192359,114.1695527,7a,75y,90t/data=!3m8!1e1!3m6!1s1O2g5ZiEyfWcpkPNWAgEtA!2e0!5s20251201T000000!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3D1O2g5ZiEyfWcpkPNWAgEtA%26yaw%3D0!7i16384!8i8192!4m4!3m3!8m2!3d22.3194153!4d114.169502?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_open_01_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'09.9%22N+114%C2%B010'10.2%22E/@22.3194153,114.169502,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.3194153!4d114.169502?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_open_02_google_street_1.png` | Mar 2024 | street-level review | [Source](https://www.google.com/maps/@22.3213428,114.167673,8a,90y,90t/data=!3m7!1e1!3m5!1sxEPlHbMmyJJv4MsBUHZX0w!2e0!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3DxEPlHbMmyJJv4MsBUHZX0w%26yaw%3D0!7i16384!8i8192?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_open_02_google_street_2.png` | Mar 2024 | street-level review | [Source](https://www.google.com/maps/@22.3213428,114.167673,8a,90y,270h,90t/data=!3m8!1e1!3m6!1sxEPlHbMmyJJv4MsBUHZX0w!2e0!5s20240301T000000!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3DxEPlHbMmyJJv4MsBUHZX0w%26yaw%3D270!7i16384!8i8192?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_open_02_google_street_3.png` | Dec 2025 | street-level review | [Source](https://www.google.com/maps/@22.3213315,114.1675902,7a,75y,270h,90t/data=!3m8!1e1!3m6!1sl-WxdpNj_A-sDhYL0WODJg!2e0!5s20251201T000000!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3Dl-WxdpNj_A-sDhYL0WODJg%26yaw%3D270!7i16384!8i8192?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_open_02_google_street_4.png` | Dec 2020 | street-level review | [Source](https://www.google.com/maps/@22.3213661,114.1676431,7a,75y,270h,90t/data=!3m8!1e1!3m6!1s6Aw4Sj1iQ1VJyPd2EqSQag!2e0!5s20201201T000000!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3D6Aw4Sj1iQ1VJyPd2EqSQag%26yaw%3D270!7i16384!8i8192?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_open_02_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'16.9%22N+114%C2%B010'03.3%22E/@22.3213499,114.167578,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.3213499!4d114.167578?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_open_03_google_street_1.png` | Mar 2024 | street-level review | [Source](https://www.google.com/maps/@22.317376,114.1698209,7a,90y,90t/data=!3m7!1e1!3m5!1sYyoB1P_et-7Le2TBJoBy3A!2e0!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3DYyoB1P_et-7Le2TBJoBy3A%26yaw%3D0!7i16384!8i8192?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_open_03_google_street_2.png` | Mar 2024 | street-level review | [Source](https://www.google.com/maps/@22.317376,114.1698209,7a,90y,90h,90t/data=!3m8!1e1!3m6!1sYyoB1P_et-7Le2TBJoBy3A!2e0!5s20240301T000000!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3DYyoB1P_et-7Le2TBJoBy3A%26yaw%3D90!7i16384!8i8192?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_open_03_google_street_3.png` | Oct 2019 | street-level review | [Source](https://www.google.com/maps/@22.3173992,114.1698162,8a,75y,90h,90t/data=!3m8!1e1!3m6!1suhEMAOdcqQ_nPOYpPgOEkA!2e0!5s20191001T000000!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3DuhEMAOdcqQ_nPOYpPgOEkA%26yaw%3D90!7i16384!8i8192?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_open_03_google_street_4.png` | Dec 2025 | street-level review | [Source](https://www.google.com/maps/@22.3174212,114.169871,7a,75y,90h,90t/data=!3m8!1e1!3m6!1sIcdypI4L25h7j0ZRN3nlIA!2e0!5s20251201T000000!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3DIcdypI4L25h7j0ZRN3nlIA%26yaw%3D90!7i16384!8i8192?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_open_03_google_street_5.png` | Feb 2021 | street-level review | [Source](https://www.google.com/maps/@22.3173756,114.1698213,8a,75y,90h,90t/data=!3m8!1e1!3m6!1sa6wGEgMx8IOgYet-znhtEw!2e0!5s20210201T000000!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3Da6wGEgMx8IOgYet-znhtEw%26yaw%3D90!7i16384!8i8192?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_open_03_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'02.6%22N+114%C2%B010'11.6%22E/@22.3173838,114.1698931,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.3173838!4d114.1698931?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_open_04_google_street_1.png` | Sep 2014 | street-level review | [Source](https://www.google.com/maps/@22.3209858,114.1707077,3a,90y,90t/data=!3m7!1e1!3m5!1sCIHM0ogKEICAgIDq84Kc8AE!2e10!6shttps:%2F%2Flh3.googleusercontent.com%2Fgpms-cs-s%2FAM4Q-U9Oo_TFIm3AJrl2LmAnxblUEev12_f7Xq0TpBV11zwDthLcdKYo0VNWy4iUMf0IBdxfot3_o3eoEBsWhNAlIlNIqxQyGZW18t74FpS39gxIE7BYg1w480bPQOcqA8Fd0UkzuaMhVA%3Dw900-h600-k-no-pi0-ya123-ro0-fo100!7i10240!8i5120?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_open_04_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'15.6%22N+114%C2%B010'14.4%22E/@22.3209905,114.1706745,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.3209905!4d114.1706745?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_open_05_google_street_1.png` | Dec 2018 | street-level review | [Source](https://www.google.com/maps/@22.3187365,114.1713441,3a,90y,90t/data=!3m7!1e1!3m5!1sCIHM0ogKEICAgIDE1tXf-wE!2e10!6shttps:%2F%2Flh3.googleusercontent.com%2Fgpms-cs-s%2FAM4Q-U-t4ncHr3QUnrKvPzZWb3KuAwk_43gO10naLErTnxv_sBi7qy1hV0FSEcptDTZBO1rfakY7tVeH1-_LsK5dKb7l2HM0-BKJ6jYy5lXvP1jpjKyUJ3oDais51cioX6zJ17JBusQnXQ%3Dw900-h600-k-no-pi0-ya0-ro0-fo100!7i3888!8i1944?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_open_05_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'07.6%22N+114%C2%B010'16.8%22E/@22.3187639,114.1713301,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.3187639!4d114.1713301?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_narrow_01_google_street_1.png` | Jan 2018 | street-level review | [Source](https://www.google.com/maps/@22.3179142,114.1674543,8a,90y,90t/data=!3m7!1e1!3m5!1sCIHM0ogKEICAgIDq7fSC1gE!2e10!6shttps:%2F%2Flh3.googleusercontent.com%2Fgpms-cs-s%2FAM4Q-U_Ij4KXK5NnDJUkcqxGsimFz2FMaUpqtmKedYoMN-5FPSaRErocnaK4tzcv8JKCAaGjLMSGB8djKWjVMIahogcGsMs5dJneGLULB4ESjb-jf4keb-ZHJzY5WjG1onFX41rSWOau5g%3Dw900-h600-k-no-pi0-ya190.6282653808594-ro0-fo100!7i5376!8i2688?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_narrow_01_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'04.6%22N+114%C2%B010'03.1%22E/@22.317938,114.1675337,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.317938!4d114.1675337?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_narrow_02_google_street_1.png` | Dec 2022 | street-level review | [Source](https://www.google.com/maps/@22.3200795,114.1681026,8a,90y,270h,90t/data=!3m7!1e1!3m5!1sulSaQGtuW8Tm06qj57TGGA!2e0!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3DulSaQGtuW8Tm06qj57TGGA%26yaw%3D270!7i16384!8i8192?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_narrow_02_google_street_2.png` | Dec 2020 | street-level review | [Source](https://www.google.com/maps/@22.3200786,114.1681034,8a,75y,180h,90t/data=!3m8!1e1!3m6!1sWM_2P2iOhrB6Ui8tyajigg!2e0!5s20201201T000000!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3DWM_2P2iOhrB6Ui8tyajigg%26yaw%3D180!7i16384!8i8192?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_narrow_02_google_street_3.png` | Dec 2025 | street-level review | [Source](https://www.google.com/maps/@22.3200991,114.1680636,23a,75y,180h,90t/data=!3m8!1e1!3m6!1sVZP_T5nl3NRFAk5udjZnpQ!2e0!5s20251201T000000!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3DVZP_T5nl3NRFAk5udjZnpQ%26yaw%3D180!7i16384!8i8192?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_narrow_02_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'12.1%22N+114%C2%B010'05.1%22E/@22.3200171,114.1680796,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.3200171!4d114.1680796?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_narrow_03_google_street_1.png` | Dec 2019 | street-level review | [Source](https://www.google.com/maps/@22.3183333,114.1690645,3a,90y,90t/data=!3m7!1e1!3m5!1sCIHM0ogKEICAgIDM1Ke4zQE!2e10!6shttps:%2F%2Flh3.googleusercontent.com%2Fgpms-cs-s%2FAM4Q-U8P-SYoZzNSFMX7UBV28GtBLvkTrWDG46wSovjRMJ5_SMi13bJbL63QnVOL4uDjUcItutHPzRyE7Vu75tH2q55JCcyaDZb6uNWAoAqQUGByUaYJ4p3ByMLHKpyDwBip1rHx1SXWpg%3Dw900-h600-k-no-pi0-ya177.75-ro0-fo100!7i6080!8i3040?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_narrow_03_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'05.8%22N+114%C2%B010'08.5%22E/@22.3182852,114.1690264,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.3182852!4d114.1690264?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_narrow_04_google_street_1.png` | Apr 2016 | street-level review | [Source](https://www.google.com/maps/@22.3184852,114.1700683,3a,90y,90t/data=!3m7!1e1!3m5!1sCIHM0ogKEICAgIDcje6lvQE!2e10!6shttps:%2F%2Flh3.googleusercontent.com%2Fgpms-cs-s%2FAM4Q-U9-bY2cJV-xgqzbYNppWK-Pkjc9lni4kyWhanmjJaT1cVV_gp8pCzeGgos4-GPi2VGMYBWGhE8gqJQwL8GAPwW9tileqS9TofOPV0S6fxsq1_2CtG58YpM-iUYR9sANmasN9AAp%3Dw900-h600-k-no-pi0-ya230-ro0-fo100!7i8704!8i4352?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_narrow_04_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'06.5%22N+114%C2%B010'12.1%22E/@22.3184706,114.1700359,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.3184706!4d114.1700359?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_narrow_05_google_street_1.png` | Dec 2025 | street-level review | [Source](https://www.google.com/maps/@22.3202069,114.1689799,22a,90y,90t/data=!3m7!1e1!3m5!1srVO3pRb1wixZnpG8xhlGBQ!2e0!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3DrVO3pRb1wixZnpG8xhlGBQ%26yaw%3D0!7i16384!8i8192?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_narrow_05_google_street_2.png` | Dec 2021 | street-level review | [Source](https://www.google.com/maps/@22.3201916,114.1689633,7a,75y,90t/data=!3m8!1e1!3m6!1s75fGA72dTJ3znxnpolLbsA!2e0!5s20211201T000000!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3D75fGA72dTJ3znxnpolLbsA%26yaw%3D0!7i16384!8i8192?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_narrow_05_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'12.7%22N+114%C2%B010'08.2%22E/@22.3201874,114.1689512,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.3201874!4d114.1689512?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_contrast_01_google_street_1.png` | Dec 2025 | street-level review | [Source](https://www.google.com/maps/@22.3177005,114.17127,24a,90y,90t/data=!3m7!1e1!3m5!1s4nLT0Io0wgmKf-rvhQPdPA!2e0!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3D4nLT0Io0wgmKf-rvhQPdPA%26yaw%3D0!7i16384!8i8192?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_contrast_01_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'03.8%22N+114%C2%B010'16.2%22E/@22.317715,114.1711514,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.317715!4d114.1711514?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_contrast_02_google_street_1.png` | Aug 2016 | street-level review | [Source](https://www.google.com/maps/@22.317423,114.168391,3a,90y,90t/data=!3m7!1e1!3m5!1sCIHM0ogKEICAgICE49m7mwE!2e10!6shttps:%2F%2Flh3.googleusercontent.com%2Fgpms-cs-s%2FAM4Q-U_zHT8Mj0zc5m2FONV0o5tHZ8sK77Xa-UMOWh0F9CbvZ2uPIEBIjbDc-2vuyqaPDgV9lPzT-8G2TfhRIfwjux9H679jWWqhRtdZp6f8rl1fj_pHbjIU4Cq8_xuytye5uzg1-3AiBw%3Dw900-h600-k-no-pi0-ya0-ro0-fo100!7i5376!8i2688?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_contrast_02_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'02.4%22N+114%C2%B010'06.1%22E/@22.3173276,114.1683605,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.3173276!4d114.1683605?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_contrast_03_google_1.png` | Dec 2018 | rejected indoor panorama | [Source](https://www.google.com/maps/@22.3178281,114.1687386,3a,90y,90t/data=!3m7!1e1!3m5!1sCIHM0ogKEICAgICkxt64wAE!2e10!6shttps:%2F%2Flh3.googleusercontent.com%2Fgpms-cs-s%2FAM4Q-U9HciH1kZjzKFB9sEH6IcBCmENoL8wHck2hdMy1OW70n8OennTSdAuy3qyYOTooU4ujH3fnWrthdagpRPtiDO5Z9qs9kiX6iRAYnTBu7U6KXBMeAMAVOeS9B6kdYRbIYCJi9eAa1A%3Dw900-h600-k-no-pi0-ya1.8130493164061932-ro0-fo100!7i5760!8i2880) |
| `B_contrast_03_google_2.png` | Mar 2024 | bus-obstructed official view | [Source](https://www.google.com/maps/place/22%C2%B019%2708.5%22N+114%C2%B010%2706.0%22E/@22.3191351,114.1683425,7a,75y,173.95h,90t/data=!3m7!1e1!3m5!1stLR2GH_JmyrPDZF4sELr1Q!2e0!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3DtLR2GH_JmyrPDZF4sELr1Q%26yaw%3D173.95186526066624!7i16384!8i8192!4m4!3m3!8m2!3d22.3190232!4d114.168343) |
| `B_contrast_03_google_3.png` | Dec 2020 | official historical view | [Source](https://www.google.com/maps/place/22%C2%B019'08.5%22N+114%C2%B010'06.0%22E/@22.3191753,114.1683408,7a,75y,173.95h,90t/data=!3m8!1e1!3m6!1sCjTN5jSI4aJWzad1Y-ry2w!2e0!5s20201201T000000!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3DCjTN5jSI4aJWzad1Y-ry2w%26yaw%3D173.95186526066624!7i16384!8i8192!4m4!3m3!8m2!3d22.3190232!4d114.168343?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_contrast_03_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'08.5%22N+114%C2%B010'06.0%22E/@22.3190232,114.168343,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.3190232!4d114.168343?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_contrast_03_open3dhk_1.png` | date not shown | blank application/controls unavailable; no point or imagery established | [Source](https://3d.map.gov.hk/mapviewer/app/) |
| `B_contrast_04_google_street_1.png` | Mar 2024 | street-level review | [Source](https://www.google.com/maps/@22.3210496,114.1683404,8a,90y,90t/data=!3m7!1e1!3m5!1sZkEnAh8EqSETH3tcSRse6A!2e0!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3DZkEnAh8EqSETH3tcSRse6A%26yaw%3D0!7i16384!8i8192?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_contrast_04_google_street_2.png` | Nov 2020 | street-level review | [Source](https://www.google.com/maps/@22.3210606,114.1683328,8a,75y,90h,90t/data=!3m8!1e1!3m6!1sHpGA14dOvWQ1eYhKyz_5Zw!2e0!5s20201101T000000!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3DHpGA14dOvWQ1eYhKyz_5Zw%26yaw%3D90!7i16384!8i8192?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_contrast_04_google_street_3.png` | Dec 2025 | street-level review | [Source](https://www.google.com/maps/@22.321068,114.1683142,35a,75y,90h,90t/data=!3m8!1e1!3m6!1sGRXd6BTMDTDvt6msD49BTQ!2e0!5s20251201T000000!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3DGRXd6BTMDTDvt6msD49BTQ%26yaw%3D90!7i16384!8i8192?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_contrast_04_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'15.9%22N+114%C2%B010'06.2%22E/@22.321072,114.1683956,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.321072!4d114.1683956?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_contrast_05_google_street_1.png` | Mar 2024 | street-level review | [Source](https://www.google.com/maps/@22.319441,114.170294,8a,90y,90t/data=!3m7!1e1!3m5!1sHx2MsVB1tivBuxxQ_7ostQ!2e0!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3DHx2MsVB1tivBuxxQ_7ostQ%26yaw%3D0!7i16384!8i8192?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_contrast_05_google_street_2.png` | Mar 2024 | street-level review | [Source](https://www.google.com/maps/@22.319441,114.170294,8a,90y,90t/data=!3m7!1e1!3m5!1sHx2MsVB1tivBuxxQ_7ostQ!2e0!6shttps:%2F%2Fstreetviewpixels-pa.clients6.google.com%2Fv1%2Fthumbnail%3Fcb_client%3Dmaps_sv.tactile%26w%3D900%26h%3D600%26pitch%3D0%26panoid%3DHx2MsVB1tivBuxxQ_7ostQ%26yaw%3D0!7i16384!8i8192?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
| `B_contrast_05_google_aerial_1.png` | date not shown | aerial/3D review; red pin tip marks original coordinates | [Source](https://www.google.com/maps/place/22%C2%B019'09.8%22N+114%C2%B010'13.1%22E/@22.3193776,114.1703166,50m/data=!3m1!1e3!4m4!3m3!8m2!3d22.3193776!4d114.1703166?entry=ttu&g_ep=EgoyMDI2MTAyMC4wIKXMDSoASAFQAw%3D%3D) |
