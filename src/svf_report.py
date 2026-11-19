"""Readable methods record and panel c from executed standalone SVF results."""
import csv
import json
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D


def table(rows):
    if not rows:
        return 'None.'
    keys = list(rows[0])
    def fmt(v):
        if v is None:
            return 'undefined'
        return f'{v:.12g}' if isinstance(v, float) else str(v)
    return '| '+' | '.join(keys)+' |\n| '+' | '.join(['---']*len(keys))+' |\n'+'\n'.join(
        '| '+' | '.join(fmt(row[k]) for k in keys)+' |' for row in rows)


def draw_svf_panel(ax, rows, summaries):
    from .svf_statistics import included, is_buried
    colours = {'open': '#0072B2', 'narrow': '#D55E00', 'contrast': '#009E73'}
    resolutions = [.5, 1, 5, 30]
    for cls, colour in colours.items():
        for scenario, style in [('S', '-'), ('F', '--')]:
            subset = [r for r in rows if r['class'] == cls and r['scenario'] == scenario]
            for pid in sorted({r['point_id'] for r in subset}):
                points = {float(r['res_m']): r for r in subset if r['point_id'] == pid}
                # NaN gaps prevent lines crossing an excluded resolution.
                y = [float(points[x]['dsvf_vs_0p5']) if included(points[x]) else np.nan for x in resolutions]
                ax.plot(resolutions, y, style, color=colour, alpha=.17, lw=.7)
                if scenario == 'S':
                    buried = [r for r in points.values() if is_buried(r)]
                    ax.scatter([float(r['res_m']) for r in buried], [float(r['dsvf_vs_0p5']) for r in buried],
                               marker='x', color=colour, alpha=.65, s=23, linewidths=.8)
            selected = {float(r['res_m']): r for r in summaries if r['class'] == cls and r['scenario'] == scenario}
            y = [selected[x]['mean_dsvf'] if selected[x]['n'] else np.nan for x in resolutions]
            ax.plot(resolutions, y, style, color=colour, lw=2.1, marker='o', markersize=4)
    ax.axhline(0, color='.5', lw=.7)
    ax.set_xscale('log'); ax.set_xticks(resolutions, labels=['0.5','1','5','30'])
    ax.set(xlabel='DSM resolution (m)', ylabel='Mean ΔSVF vs 0.5 m (same scenario)')
    handles = [Line2D([],[],color=c,lw=2,label=cls.capitalize()) for cls,c in colours.items()]
    handles += [Line2D([],[],color='.2',ls='-',label='S: all points'),
                Line2D([],[],color='.2',ls='--',label='F: non-buried only'),
                Line2D([],[],color='.2',marker='x',ls='',label='Buried (shown on S only)')]
    ax.legend(handles=handles,fontsize=8,loc='upper left',ncols=2)
    cells=[]
    for cls in colours:
        entries = {float(r['res_m']):r for r in summaries if r['class']==cls and r['scenario']=='F'}
        cells.append([f"S n=5; F n={entries[x]['n']}\nburied={entries[x]['buried_count']}" if entries[x]['n']
                      else f"S n=5; F undefined (n=0)\nburied={entries[x]['buried_count']}" for x in resolutions])
    counts=ax.table(cellText=cells,rowLabels=[c.capitalize() for c in colours],
                    colLabels=['0.5 m','1 m','5 m','30 m'],cellLoc='center',bbox=[0,-.56,1,.36])
    counts.auto_set_font_size(False);counts.set_fontsize(8)
    for cell in counts.get_celld().values():
        cell.set_edgecolor('.8');cell.set_linewidth(.5)
    ax.grid(alpha=.15)
    ax.text(0,-.65,'S: n=5 in every class/resolution. F excludes buried records; retained point sets vary.',
            transform=ax.transAxes,fontsize=8,va='top')


def save_svg(fig, path):
    fig.savefig(path, metadata={'Date':None})
    path.write_text('\n'.join(line.rstrip() for line in path.read_text().splitlines())+'\n')


def make_panel(root):
    from .svf_statistics import summarise
    with (root/'data/verification/svf_points.csv').open() as handle:
        rows=list(csv.DictReader(handle))
    fig,ax=plt.subplots(figsize=(10,7.8))
    fig.subplots_adjust(left=.11,right=.97,top=.93,bottom=.39)
    draw_svf_panel(ax,rows,summarise(rows))
    ax.set_title('(c) SVF change by footway class and observer scenario')
    fig.savefig(root/'figures/panel_c_dsvf.png',dpi=180)
    save_svg(fig,root/'figures/panel_c_dsvf.svg')
    plt.close(fig)


def make_methods(root):
    r = json.loads((root/'data/processed/svf_sf/results.json').read_text())
    p = r['provenance']; t = r['runtimes']
    checks = [{'criterion':c['criterion'],'status':c['status'],'evidence':json.dumps(c['evidence'])} for c in r['checks']]
    source = [{'file':key,'sha256':value} for key,value in p['files'].items()]
    function = [{'function':key,'source_sha256':value} for key,value in p['function_hashes'].items()]
    failures = [d for d in r['buffer_differences'] if d['n'] and d['abs_delta240_180'] >= .01]
    stamp = datetime.now(ZoneInfo('Asia/Hong_Kong')).isoformat(timespec='seconds')
    text = f'''# Standalone surface and fixed-height SVF pilot

Executed record: {stamp}. CRS: EPSG:2326. Only the 15 frozen B points are used. Raw rasters, point coordinates and the P5/pre-SVF notebooks are read-only. The QGIS app, installed plugin, code signing and quarantine flags were not modified. No QGIS process or GUI is required for these calculations.

## Engine and reproducibility

Installed plugin: the UMEP Processing plugin under the active QGIS profile (`python/plugins/processing_umep`; on macOS typically `$HOME/Library/Application Support/QGIS/QGIS4/profiles/default/python/plugins/processing_umep`). UMEP {p['UMEP_version']}; UMEP for Processing {p['processing_umep_version']}. The GUI parameter audit is [umep_svf_audit.md](umep_svf_audit.md).

`src/umep_core.py` parses the installed source using Python AST and executes only four unchanged function definitions: `create_patches`, `annulus_weight`, `shadowingfunctionglobalradiation`, and `svfForProcessing153`. The SVF entry point is `functions/svf_functions.py::svfForProcessing153`. No plugin package initialiser, Qt, QGIS, GDAL binding or numba is imported. A minimal feedback object supplies progress/cancellation methods. Source hashes below distinguish this invocation from a rewritten SVF algorithm.

{table(source)}

{table(function)}

Plugin tree SHA256 before: `{r['plugin_tree_sha256_before']}`. After: `{r['plugin_tree_sha256_after']}`. The run asserts equality of every file in the plugin tree. A separate protected-file manifest checks the original repository inputs against the task-start baseline.

Engine environment: `.venv-svf` at the repository root; Python `{r['python'].splitlines()[0]}`; NumPy {r['numpy']}; rasterio {r['rasterio']}. This environment was created with `--system-site-packages` and shares a read-only NumPy from a standalone Python 3.12 runtime installed outside the repository; rasterio is installed in the separate environment. It is not QGIS Python. `PYTHONNOUSERSITE=1` excludes unrelated user packages. A fresh isolated environment can install `requirements-svf-engine.txt`; the notebook/plot runner uses the existing project `.venv`.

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

{table(r['synthetic'])}

The canyon difference from the analytical target includes the finite sky-patch and raster approximations. Passing a ±0.03 tolerance does not establish finer absolute accuracy.

## Window gate: all 15 points at 1 m

{table(r['window_validation'])}

Gate: every absolute difference < 0.005. This tests the specific 1 m cases, not arbitrary landscapes or every native-resolution ray.

## Zero-height agreement: all 15 points at 0.5 m

F is rerun at each local native DSM surface height and compared with S using the same native window. This tests implementation agreement, not independent observational accuracy.

{table(r['height0_validation'])}

Gate: every absolute difference < 0.02.

## Buffer convergence

All 120/180/240 m values and realised snapped window bounds are in `data/verification/svf_buffer_convergence.csv`. The following table reports every 180-to-240 m comparison; the target is < 0.01 for valid comparisons. Buried F rows are displayed as undefined with n=0 and do not enter the maximum or pass statistic. The raw buffer CSV retains audit-only zero values. These windows are a convergence diagnostic rather than proof that distant obstacles have no influence.

{table(r['buffer_differences'])}

Failures: {json.dumps(failures)}.

## Point results and consistency

`data/verification/svf_points.csv` contains 120 rows, with `dsvf_vs_0p5 = SVF_r - SVF_0p5` for the same point and scenario. No S-to-F subtraction is used in this column. S means use all five purposively selected points per class. F means use only non-buried points, with effective n reported in every row. These are conditional descriptive comparisons, not independent population estimates. The same sample filter applies to the standalone panel and the assembled pilot figure; the unmodified 120-row point CSV remains an audit record.

{table(r['class_means'])}

Non-buried F < S exceptions beyond the declared 1e-12 numerical tolerance: {json.dumps(r['checks'][6]['evidence']['exceptions'])}. Literal negative differences within floating-point tolerance: {json.dumps(r['checks'][6]['evidence']['roundoff_only'])}.

## Acceptance checks

{table(checks)}

P8 is completed after the local commit; the protected-file evidence is saved in `data/verification/svf_integrity.json`. Hash values and pass flags in that file are frozen evidence of the private originals, not a live assertion about this public export; see [PUBLIC_EXPORT_PROVENANCE.md](../data/verification/PUBLIC_EXPORT_PROVENANCE.md). Untracked PNG outputs are deliberately excluded. No TIFF, ZIP or PNG is added to Git.

## Measured runtimes

Original S surface-map calls: {t['surface_map_calls']}; cumulative measured core time {t['surface_core_seconds']:.6f} s. Synthetic calls: {t['synthetic_seconds']:.6f} s. F production plus height-zero checks: {t['F_points_and_height0_seconds']:.6f} s; F buffers: {t['F_buffer_seconds']:.6f} s. Current assembly wall time (including cache reading, checks, synthetic calls and F calls): {t['assembly_wall_seconds_this_run']:.6f} s. The original S timings include normal machine contention, not a controlled performance benchmark. Per-call timings remain in ignored cache metadata.

## Pilot figure v1 and Tables 1–2

The notebook also runs `src/pilot_figure.py::build`. Panel (a) shows the P5 core DSM and direct 1/5/30 m valid-only block means on its frozen origin, with all A/B points. Panel (b) shows Δz by A/B class. The unchanged P5 helper is reused in memory; all 120 samples are checked against the saved P5 audit at its printed precision and full-core metrics against saved full-precision outputs (1e-12 tolerance). The P5 notebook and source rasters are not edited or executed.

Panel (c) uses the original SVF external domain/windows and the corrected non-buried F reporting policy. S point records and S means are checked exactly against the published `data/verification/svf_points.csv` and `data/verification/svf_class_summary.csv` (historically compared to a local pre-publication revision, not part of public Git history). Table 1 (`tables/table_1_dsm_errors.csv`) reports full-core and A/B elevation metrics with n and sample units. Table 2 (`tables/table_2_svf.csv`) reports paired S/F class means with separate n, F buried counts and undefined flags. Schema, units and sample-membership limits are documented in `tables/README.md`; `data/verification/pilot_v1_qa.json` records the executed gates. Local figure exports are `figures/pilot_figure_v1.png`, `.svg` and `.pdf`; PNG and TIFF files are excluded from Git.

## Scope and sources

This single Mong Kok core and 15 purposively selected desktop-screened footway candidates support a pilot sensitivity comparison. The 2020 0.5 m DSM is a reference, not ground truth. There is no new field validation, vegetation transmission model, wall scheme, uncertainty interval or multi-origin experiment here. Resolution, surface mixing, observer burial and raster horizontal support all affect interpretation; ΔSVF cannot be attributed solely to elevation measurement error.

The [official UMEP SVF manual](https://umep-docs.readthedocs.io/en/latest/pre-processor/Urban%20Geometry%20Sky%20View%20Factor%20Calculator.html) describes the SVF definition and Lindberg and Grimmond (2010) shadow-casting method. The installed source and unchanged GUI audit are the exact implementation/parameter evidence for this run.
'''
    (root/'docs/svf_methods.md').write_text(text)
