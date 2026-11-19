# Standalone surface and fixed-height SVF pilot

Executed record: 2026-10-27T13:45:31+08:00. CRS: EPSG:2326. Only the 15 frozen B points are used. Raw rasters, point coordinates and the P5/pre-SVF notebooks are read-only. The QGIS app, installed plugin, code signing and quarantine flags were not modified. No QGIS process or GUI is required for these calculations.

## Engine and reproducibility

Installed plugin: the UMEP Processing plugin under the active QGIS profile (`python/plugins/processing_umep`; on macOS typically `$HOME/Library/Application Support/QGIS/QGIS4/profiles/default/python/plugins/processing_umep`). UMEP 4.6; UMEP for Processing 3.0. The GUI parameter audit is [umep_svf_audit.md](umep_svf_audit.md).

`src/umep_core.py` parses the installed source using Python AST and executes only four unchanged function definitions: `create_patches`, `annulus_weight`, `shadowingfunctionglobalradiation`, and `svfForProcessing153`. The SVF entry point is `functions/svf_functions.py::svfForProcessing153`. No plugin package initialiser, Qt, QGIS, GDAL binding or numba is imported. A minimal feedback object supplies progress/cancellation methods. Source hashes below distinguish this invocation from a rewritten SVF algorithm.

| file | sha256 |
| --- | --- |
| util/SEBESOLWEIGCommonFiles/create_patches.py | 7550161261b74c0a3369958bc33413c4aa2609e1e936d74648b1fba6b901b22f |
| util/shadowingfunctions.py | c71f43c119fc791e5887774f3035fc4f2c720e731ada352150fde259afeb13f6 |
| functions/svf_functions.py | 33c84880cc625d2b57a3d7c9d79d2ba19748391ed59d4756734b7e685fc8f328 |

| function | source_sha256 |
| --- | --- |
| create_patches | 47bda40ac7916bac3e1c02dd95e24059ef644df3e824be0daa27591590b7fdc5 |
| shadowingfunctionglobalradiation | 23e149ed3c70770759c34706e0d01353f37c969b649dfca6ea11c0d4ba5b0e82 |
| annulus_weight | d435b1cb7cd2146d6c708dccd354d1fa6906543234cefd97eba0515cc0ac0ca6 |
| svfForProcessing153 | 58e0f3b30e94e1a6ddf04ac15ea2bb39dedfe7e94302def01936e14a60282bc6 |

Plugin tree SHA256 before: `d1d72ac6c5a808a0c9e2e14625251059d64c9611434703038c7bd3967025eb38`. After: `d1d72ac6c5a808a0c9e2e14625251059d64c9611434703038c7bd3967025eb38`. The run asserts equality of every file in the plugin tree. A separate protected-file manifest checks the original repository inputs against the task-start baseline.

Engine environment: `.venv-svf` at the repository root; Python `3.12.14 (main, Aug 25 2026, 13:50:33) [Clang 22.1.3 ]`; NumPy 2.3.5; rasterio 1.5.2. This environment was created with `--system-site-packages` and shares a read-only NumPy from a standalone Python 3.12 runtime installed outside the repository; rasterio is installed in the separate environment. It is not QGIS Python. `PYTHONNOUSERSITE=1` excludes unrelated user packages. A fresh isolated environment can install `requirements-svf-engine.txt`; the notebook/plot runner uses the existing project `.venv`.

Run the analysis and save the notebook outputs with:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/run_svf_notebook.py
```

Or run only the engine:

```bash
PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 GDAL_PAM_ENABLED=NO .venv-svf/bin/python -m src.svf_run
```

The engine reads input GeoTIFFs without modification. Numerical arrays/maps and timings are cached in gitignored `data/processed/svf_sf/`; each S cache is keyed by input array bytes, resolution, original source hashes, settings and loader bytes, and its saved array SHA256 is checked before reuse. Deleting that cache forces full recalculation. The printed assembly runtime on a cached run is not the original surface-map runtime.

## Shared domain and settings

The unchanged pre-SVF domain is 990 × 990 m; bounds [835017.5, 819532.5, 836007.5, 820522.5]. The upper-left pixel edge is (835017.5, 820522.5). Existing 0.5/1/5/30 m DSMs are reused without resampling. DTM_0.5 + 1.5 m gives the frozen observer elevation; these values and buried flags are read from the unchanged `observers.csv` and cross-checked against DSM samples.

Both scenarios use the original 153-patch sky discretisation (`create_patches(2)`), equivalent to `ANISO=True`; wall scheme off; no separate vegetation DSM. Existing trees in the CEDD DSM remain opaque surface obstacles. This is not a vegetation-free city model. The original annulus weights represent a horizontal radiative SVF, not an unweighted sky-pixel fraction. Patch altitudes are 6, 18, 30, 42, 54, 66, 78 and 90 degrees, with 31, 30, 28, 24, 19, 13, 7 and 1 azimuth samples respectively. All original patch directions and weights are saved in the ignored results JSON.

### S: surface-based UMEP

The unchanged core computes at each pixel's own DSM surface, without a pedestrian observer-height parameter. Negative DSM minima are translated to zero, matching the GUI wrapper; the same translation applies to all obstacles and receptors, preserving relative geometry. Full-domain maps are calculated at 30, 5 and 1 m. At 0.5 m, each point uses its original-grid window extending at least 240 m in all four directions, accepted only after the 1 m window/full-domain gate below. Windows snap outwards to source pixel edges; requested buffers are minimums and realised bounds are recorded in the buffer CSV. No padding or invented external observations are used.

### F: fixed elevation on raster support

`src/svf_observer.py::horizon_svf` holds z_obs fixed at DTM_0.5 + 1.5 m. For each sky azimuth, it samples the same rounded digital offsets and nominal ray distances as UMEP's shadow caster. Azimuth 0 is north and 90 is east; rows increase southwards. The horizon slope is

`h(a) = max(0, max_j ((DSM[j] - z_obs) / distance[j]))`.

A sky patch is visible when `h(a) <= tan(altitude)`; `SVF = sum_p weight[p] * visible[p]`. Weights are the unchanged UMEP horizontal annulus weights. The receiving cell supplies the raster support: the supplied original point coordinates select their containing cell, and no point is moved or replaced. Horizontal sub-pixel geometry remains unresolved, exactly as in UMEP surface-map sampling. Consequently F is a fixed-height, raster-discretised experiment; it is not exact continuous-coordinate point-to-prism ray tracing.

If `DSM_r(point) > z_obs`, the observer is inside the opaque surface column: F is assigned zero by an explicit solid-column convention. Such values are flagged and must not be interpreted as valid outdoor pedestrian exposure. These raw per-point zeros are retained only for audit. Every F summary, displayed buffer comparison and F curve excludes buried records using their flags, not a numerical zero filter. Mean ΔSVF is computed over non-buried points only, using each retained point's own native F baseline; n and the buried count accompany every class/resolution cell. Empty cells have n=0 and an undefined (blank CSV) mean, never a zero mean. At 30 m all F class means are undefined. Membership changes across resolutions; these conditional means are not a fixed-cohort trend. S still reports visibility at the artificially raised DSM surface.

At 0.5 m, F uses exactly the same point window as S. At 1/5/30 m it uses the full shared domain. The buffer test compares matched local windows for both scenarios; it does not change the production domain or select a preferred result after observing its value.

## Synthetic validation

Flat grid: 21 × 21 cells, 1 m, elevation zero, central receptor at height zero. Canyon: 401 × 121 cells, 1 m; parallel opaque walls H=20 m, first blocking sample centres 10 m either side of the floor centre, W=20 m. The open street ends are 200 m away; this is an infinite-style digital approximation, not a finite-building truth test. The centre-floor horizontal analytical target is `cos(atan(2H/W)) = 1/sqrt(1+4(H/W)^2)`. Synthetic F uses height zero for this common floor test, rather than the production pedestrian height.

| test | scenario | svf | target | seconds | pass |
| --- | --- | --- | --- | --- | --- |
| flat | S | 1 | 1 | 0.0200277080294 | True |
| flat | F | 1 | 1 | 0.00310358311981 | True |
| canyon | S | 0.468860907077 | 0.4472135955 | 0.668969082879 | True |
| canyon | F | 0.468860907077 | 0.4472135955 | 0.00341075006872 | True |

The canyon difference from the analytical target includes the finite sky-patch and raster approximations. Passing a ±0.03 tolerance does not establish finer absolute accuracy.

## Window gate: all 15 points at 1 m

| point_id | full_svf | window_svf | abs_difference |
| --- | --- | --- | --- |
| B_open_01 | 0.366803852459 | 0.366803852459 | 0 |
| B_open_02 | 0.370986310393 | 0.370986310393 | 0 |
| B_open_03 | 0.24538839421 | 0.24538839421 | 0 |
| B_open_04 | 0.268484651136 | 0.268484651136 | 0 |
| B_open_05 | 0.364154309151 | 0.364154309151 | 0 |
| B_narrow_01 | 0.177426341563 | 0.177426341563 | 0 |
| B_narrow_02 | 0.175142958192 | 0.175142958192 | 0 |
| B_narrow_03 | 0.165138631368 | 0.166533059471 | 0.00139442810254 |
| B_narrow_04 | 0.218534479754 | 0.218534479754 | 0 |
| B_narrow_05 | 0.187341719231 | 0.187341719231 | 0 |
| B_contrast_01 | 0.196155453533 | 0.196155453533 | 0 |
| B_contrast_02 | 0.360381338455 | 0.361775766557 | 0.00139442810254 |
| B_contrast_03 | 0.276795815841 | 0.276795815841 | 0 |
| B_contrast_04 | 0.129082720797 | 0.129082720797 | 0 |
| B_contrast_05 | 0.247768812946 | 0.247768812946 | 0 |

Gate: every absolute difference < 0.005. This tests the specific 1 m cases, not arbitrary landscapes or every native-resolution ray.

## Zero-height agreement: all 15 points at 0.5 m

F is rerun at each local native DSM surface height and compared with S using the same native window. This tests implementation agreement, not independent observational accuracy.

| point_id | S_0p5 | F_height0 | abs_difference |
| --- | --- | --- | --- |
| B_open_01 | 0.310865000193 | 0.310865000193 | 2.22044604925e-16 |
| B_open_02 | 0.32324061939 | 0.32324061939 | 3.88578058619e-16 |
| B_open_03 | 0.0469729838416 | 0.0469729838416 | 0 |
| B_open_04 | 0.269962774446 | 0.269962774446 | 5.55111512313e-17 |
| B_open_05 | 0.338701032866 | 0.338701032866 | 4.4408920985e-16 |
| B_narrow_01 | 0.162380210981 | 0.162380210981 | 0 |
| B_narrow_02 | 0.0109261996331 | 0.0109261996331 | 0 |
| B_narrow_03 | 0.132439070947 | 0.132439070947 | 2.77555756156e-17 |
| B_narrow_04 | 0.170593300169 | 0.170593300169 | 0 |
| B_narrow_05 | 0.199226988246 | 0.199226988246 | 2.77555756156e-17 |
| B_contrast_01 | 0.192581349224 | 0.192581349224 | 2.77555756156e-17 |
| B_contrast_02 | 0.341668281993 | 0.341668281993 | 6.10622663544e-16 |
| B_contrast_03 | 0.180500591627 | 0.180500591627 | 0 |
| B_contrast_04 | 0.106594817496 | 0.106594817496 | 4.16333634234e-17 |
| B_contrast_05 | 0.187942364346 | 0.187942364346 | 2.77555756156e-17 |

Gate: every absolute difference < 0.02.

## Buffer convergence

All 120/180/240 m values and realised snapped window bounds are in `data/verification/svf_buffer_convergence.csv`. The following table reports every 180-to-240 m comparison; the target is < 0.01 for valid comparisons. Buried F rows are displayed as undefined with n=0 and do not enter the maximum or pass statistic. The raw buffer CSV retains audit-only zero values. These windows are a convergence diagnostic rather than proof that distant obstacles have no influence.

| point_id | res_m | scenario | n | buried | svf120 | svf180 | svf240 | abs_delta240_180 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B_open_01 | 30 | S | 1 | True | 0.889150284109 | 0.882287847049 | 0.880893418947 | 0.00139442810254 |
| B_open_01 | 30 | F | 0 | True | undefined | undefined | undefined | undefined |
| B_open_01 | 5 | S | 1 | False | 0.43678445829 | 0.431316449333 | 0.427242868478 | 0.00407358085473 |
| B_open_01 | 5 | F | 1 | False | 0.438178886393 | 0.432710877435 | 0.428637296581 | 0.00407358085473 |
| B_open_02 | 30 | S | 1 | True | 0.955926817983 | 0.954532389881 | 0.953137961778 | 0.00139442810254 |
| B_open_02 | 30 | F | 0 | True | undefined | undefined | undefined | undefined |
| B_open_02 | 5 | S | 1 | True | 0.471484255065 | 0.465053654851 | 0.465053654851 | 0 |
| B_open_02 | 5 | F | 0 | True | undefined | undefined | undefined | undefined |
| B_open_03 | 30 | S | 1 | True | 0.699585773713 | 0.693155173499 | 0.693155173499 | 0 |
| B_open_03 | 30 | F | 0 | True | undefined | undefined | undefined | undefined |
| B_open_03 | 5 | S | 1 | True | 0.320009402771 | 0.309999444301 | 0.309999444301 | 0 |
| B_open_03 | 5 | F | 0 | True | undefined | undefined | undefined | undefined |
| B_open_04 | 30 | S | 1 | True | 0.99442228759 | 0.993027859487 | 0.990239003282 | 0.00278885620508 |
| B_open_04 | 30 | F | 0 | True | undefined | undefined | undefined | undefined |
| B_open_04 | 5 | S | 1 | True | 0.49302733484 | 0.49302733484 | 0.49302733484 | 0 |
| B_open_04 | 5 | F | 0 | True | undefined | undefined | undefined | undefined |
| B_open_05 | 30 | S | 1 | True | 0.76895123043 | 0.76895123043 | 0.76895123043 | 0 |
| B_open_05 | 30 | F | 0 | True | undefined | undefined | undefined | undefined |
| B_open_05 | 5 | S | 1 | False | 0.387469818679 | 0.371497628653 | 0.371497628653 | 0 |
| B_open_05 | 5 | F | 1 | False | 0.387469818679 | 0.371497628653 | 0.371497628653 | 0 |
| B_narrow_01 | 30 | S | 1 | True | 0.8036225987 | 0.8036225987 | 0.8036225987 | 0 |
| B_narrow_01 | 30 | F | 0 | True | undefined | undefined | undefined | undefined |
| B_narrow_01 | 5 | S | 1 | True | 0.534514514834 | 0.534514514834 | 0.534514514834 | 0 |
| B_narrow_01 | 5 | F | 0 | True | undefined | undefined | undefined | undefined |
| B_narrow_02 | 30 | S | 1 | True | 0.873277011648 | 0.857195118169 | 0.855800690067 | 0.00139442810254 |
| B_narrow_02 | 30 | F | 0 | True | undefined | undefined | undefined | undefined |
| B_narrow_02 | 5 | S | 1 | True | 0.740636034316 | 0.720121894777 | 0.720121894777 | 0 |
| B_narrow_02 | 5 | F | 0 | True | undefined | undefined | undefined | undefined |
| B_narrow_03 | 30 | S | 1 | True | 0.45546219307 | 0.45546219307 | 0.45546219307 | 0 |
| B_narrow_03 | 30 | F | 0 | True | undefined | undefined | undefined | undefined |
| B_narrow_03 | 5 | S | 1 | False | 0.166812243262 | 0.166812243262 | 0.166812243262 | 0 |
| B_narrow_03 | 5 | F | 1 | False | 0.178697512276 | 0.178697512276 | 0.178697512276 | 0 |
| B_narrow_04 | 30 | S | 1 | True | 0.810058372271 | 0.803627772057 | 0.803627772057 | 0 |
| B_narrow_04 | 30 | F | 0 | True | undefined | undefined | undefined | undefined |
| B_narrow_04 | 5 | S | 1 | True | 0.343167373381 | 0.335342345064 | 0.335342345064 | 0 |
| B_narrow_04 | 5 | F | 0 | True | undefined | undefined | undefined | undefined |
| B_narrow_05 | 30 | S | 1 | True | 0.964725223444 | 0.954221042376 | 0.954221042376 | 0 |
| B_narrow_05 | 30 | F | 0 | True | undefined | undefined | undefined | undefined |
| B_narrow_05 | 5 | S | 1 | True | 0.295307173652 | 0.295307173652 | 0.295307173652 | 0 |
| B_narrow_05 | 5 | F | 0 | True | undefined | undefined | undefined | undefined |
| B_contrast_01 | 30 | S | 1 | True | 0.98884457518 | 0.98326686277 | 0.98326686277 | 0 |
| B_contrast_01 | 30 | F | 0 | True | undefined | undefined | undefined | undefined |
| B_contrast_01 | 5 | S | 1 | True | 0.408033830187 | 0.399886668478 | 0.399886668478 | 0 |
| B_contrast_01 | 5 | F | 0 | True | undefined | undefined | undefined | undefined |
| B_contrast_02 | 30 | S | 1 | True | 0.720737170769 | 0.710232989701 | 0.710232989701 | 0 |
| B_contrast_02 | 30 | F | 0 | True | undefined | undefined | undefined | undefined |
| B_contrast_02 | 5 | S | 1 | False | 0.443598905581 | 0.420502648655 | 0.420502648655 | 0 |
| B_contrast_02 | 5 | F | 1 | False | 0.460436651498 | 0.437340394572 | 0.437340394572 | 0 |
| B_contrast_03 | 30 | S | 1 | True | 0.986165422428 | 0.986165422428 | 0.986165422428 | 0 |
| B_contrast_03 | 30 | F | 0 | True | undefined | undefined | undefined | undefined |
| B_contrast_03 | 5 | S | 1 | True | 0.543861039564 | 0.543861039564 | 0.543861039564 | 0 |
| B_contrast_03 | 5 | F | 0 | True | undefined | undefined | undefined | undefined |
| B_contrast_04 | 30 | S | 1 | True | 0.980587710017 | 0.97640442571 | 0.973615569505 | 0.00278885620508 |
| B_contrast_04 | 30 | F | 0 | True | undefined | undefined | undefined | undefined |
| B_contrast_04 | 5 | S | 1 | True | 0.587724422969 | 0.582256414012 | 0.574431385695 | 0.00782502831654 |
| B_contrast_04 | 5 | F | 0 | True | undefined | undefined | undefined | undefined |
| B_contrast_05 | 30 | S | 1 | True | 0.96954198865 | 0.965358704342 | 0.95581711453 | 0.009541589812 |
| B_contrast_05 | 30 | F | 0 | True | undefined | undefined | undefined | undefined |
| B_contrast_05 | 5 | S | 1 | True | 0.350270472203 | 0.350270472203 | 0.350270472203 | 0 |
| B_contrast_05 | 5 | F | 0 | True | undefined | undefined | undefined | undefined |

Failures: [].

## Point results and consistency

`data/verification/svf_points.csv` contains 120 rows, with `dsvf_vs_0p5 = SVF_r - SVF_0p5` for the same point and scenario. No S-to-F subtraction is used in this column. S means use all five purposively selected points per class. F means use only non-buried points, with effective n reported in every row. These are conditional descriptive comparisons, not independent population estimates. The same sample filter applies to the standalone panel and the assembled pilot figure; the unmodified 120-row point CSV remains an audit record.

| class | res_m | scenario | n | n_total | buried_count | n_excluded | mean_dsvf | status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| contrast | 0.5 | F | 5 | 5 | 0 | 0 | 0 | defined |
| contrast | 0.5 | S | 5 | 5 | 0 | 0 | 0 | defined |
| contrast | 1 | F | 4 | 5 | 1 | 1 | 0.0109848630562 | defined |
| contrast | 1 | S | 5 | 5 | 1 | 0 | 0.0401793473771 | defined |
| contrast | 5 | F | 1 | 5 | 4 | 4 | 0.0669490976476 | defined |
| contrast | 5 | S | 5 | 5 | 4 | 0 | 0.253274354527 | defined |
| contrast | 30 | F | 0 | 5 | 5 | 5 | undefined | undefined |
| contrast | 30 | S | 5 | 5 | 5 | 0 | 0.716938250405 | defined |
| narrow | 0.5 | F | 5 | 5 | 0 | 0 | 0 | defined |
| narrow | 0.5 | S | 5 | 5 | 0 | 0 | 0 | defined |
| narrow | 1 | F | 4 | 5 | 1 | 1 | 0.00505592637807 | defined |
| narrow | 1 | S | 5 | 5 | 1 | 0 | 0.0496036720266 | defined |
| narrow | 5 | F | 1 | 5 | 4 | 4 | 0.0329787442124 | defined |
| narrow | 5 | S | 5 | 5 | 4 | 0 | 0.274212878531 | defined |
| narrow | 30 | F | 0 | 5 | 5 | 5 | undefined | undefined |
| narrow | 30 | S | 5 | 5 | 5 | 0 | 0.639433705259 | defined |
| open | 0.5 | F | 5 | 5 | 0 | 0 | 0 | defined |
| open | 0.5 | S | 5 | 5 | 0 | 0 | 0 | defined |
| open | 1 | F | 4 | 5 | 1 | 1 | 0.016206844905 | defined |
| open | 1 | S | 5 | 5 | 1 | 0 | 0.0652150213222 | defined |
| open | 5 | F | 2 | 5 | 3 | 3 | 0.0434885503989 | defined |
| open | 5 | S | 5 | 5 | 3 | 0 | 0.155415704077 | defined |
| open | 30 | F | 0 | 5 | 5 | 5 | undefined | undefined |
| open | 30 | S | 5 | 5 | 5 | 0 | 0.596860786236 | defined |

Non-buried F < S exceptions beyond the declared 1e-12 numerical tolerance: []. Literal negative differences within floating-point tolerance: [{"point_id": "B_narrow_05", "res_m": 0.5, "F_minus_S": -2.7755575615628914e-17}, {"point_id": "B_narrow_01", "res_m": 1, "F_minus_S": -8.326672684688674e-17}, {"point_id": "B_narrow_03", "res_m": 1, "F_minus_S": -5.551115123125783e-17}, {"point_id": "B_narrow_04", "res_m": 1, "F_minus_S": -8.326672684688674e-17}].

## Acceptance checks

| criterion | status | evidence |
| --- | --- | --- |
| P1 | PASS | "Unchanged core ran; 362 plugin files unchanged" |
| P2 | PASS | [{"test": "flat", "scenario": "S", "svf": 1.0, "target": 1.0, "seconds": 0.02002770802937448, "pass": true}, {"test": "flat", "scenario": "F", "svf": 0.9999999999999998, "target": 1.0, "seconds": 0.0031035831198096275, "pass": true}, {"test": "canyon", "scenario": "S", "svf": 0.46886090707722317, "target": 0.4472135954999578, "seconds": 0.6689690828789026, "pass": true}, {"test": "canyon", "scenario": "F", "svf": 0.46886090707722383, "target": 0.4472135954999578, "seconds": 0.0034107500687241554, "pass": true}] |
| P3 | PASS | 0.0013944281025387584 |
| P4 | PASS | 6.106226635438361e-16 |
| P5 | PASS | 0.00954158981199682 |
| P6 | PASS | "120 finite SVFs in [0,1]; exactly 15 frozen B IDs" |
| P7 | PASS | {"exceptions": [], "roundoff_only": [{"point_id": "B_narrow_05", "res_m": 0.5, "F_minus_S": -2.7755575615628914e-17}, {"point_id": "B_narrow_01", "res_m": 1, "F_minus_S": -8.326672684688674e-17}, {"point_id": "B_narrow_03", "res_m": 1, "F_minus_S": -5.551115123125783e-17}, {"point_id": "B_narrow_04", "res_m": 1, "F_minus_S": -8.326672684688674e-17}], "tolerance": 1e-12} |
| P8 | POST-COMMIT CHECK | "Final Git and complete protected-file hashes checked after commit" |

P8 is completed after the local commit; the protected-file evidence is saved in `data/verification/svf_integrity.json`. Hash values and pass flags in that file are frozen evidence of the private originals, not a live assertion about this public export; see [PUBLIC_EXPORT_PROVENANCE.md](../data/verification/PUBLIC_EXPORT_PROVENANCE.md). Untracked PNG outputs are deliberately excluded. No TIFF, ZIP or PNG is added to Git.

## Measured runtimes

Original S surface-map calls: 123; cumulative measured core time 2075.609470 s. Synthetic calls: 0.695511 s. F production plus height-zero checks: 0.285400 s; F buffers: 0.105430 s. Current assembly wall time (including cache reading, checks, synthetic calls and F calls): 1.978518 s. The original S timings include normal machine contention, not a controlled performance benchmark. Per-call timings remain in ignored cache metadata.

## Pilot figure v1 and Tables 1–2

The notebook also runs `src/pilot_figure.py::build`. Panel (a) shows the P5 core DSM and direct 1/5/30 m valid-only block means on its frozen origin, with all A/B points. Panel (b) shows Δz by A/B class. The unchanged P5 helper is reused in memory; all 120 samples are checked against the saved P5 audit at its printed precision and full-core metrics against saved full-precision outputs (1e-12 tolerance). The P5 notebook and source rasters are not edited or executed.

Panel (c) uses the original SVF external domain/windows and the corrected non-buried F reporting policy. S point records and S means are checked exactly against the published `data/verification/svf_points.csv` and `data/verification/svf_class_summary.csv` (historically compared to a local pre-publication revision, not part of public Git history). Table 1 (`tables/table_1_dsm_errors.csv`) reports full-core and A/B elevation metrics with n and sample units. Table 2 (`tables/table_2_svf.csv`) reports paired S/F class means with separate n, F buried counts and undefined flags. Schema, units and sample-membership limits are documented in `tables/README.md`; `data/verification/pilot_v1_qa.json` records the executed gates. Local figure exports are `figures/pilot_figure_v1.png`, `.svg` and `.pdf`; PNG and TIFF files are excluded from Git.

## Scope and sources

This single Mong Kok core and 15 purposively selected desktop-screened footway candidates support a pilot sensitivity comparison. The 2020 0.5 m DSM is a reference, not ground truth. There is no new field validation, vegetation transmission model, wall scheme, uncertainty interval or multi-origin experiment here. Resolution, surface mixing, observer burial and raster horizontal support all affect interpretation; ΔSVF cannot be attributed solely to elevation measurement error.

The [official UMEP SVF manual](https://umep-docs.readthedocs.io/en/latest/pre-processor/Urban%20Geometry%20Sky%20View%20Factor%20Calculator.html) describes the SVF definition and Lindberg and Grimmond (2010) shadow-casting method. The installed source and unchanged GUI audit are the exact implementation/parameter evidence for this run.
