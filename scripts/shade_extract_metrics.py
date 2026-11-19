#!/usr/bin/env python3
"""Shade run: sample UMEP Daily Shadow Pattern outputs at the 15 B points and
score each coarsened DSM against the 0.5 m reference.

Run with the project .venv:
  .venv/bin/python scripts/shade_extract_metrics.py              # real UMEP outputs
  .venv/bin/python scripts/shade_extract_metrics.py --source fraction
  .venv/bin/python scripts/shade_extract_metrics.py --selftest   # synthetic rasters, temp dir only

Inputs (config/shade_run_config.json), per resolution tag 0p5m/1m/5m/30m:
  data/processed/shade/{tag}/Shadow_YYYYMMDD_HHMM_LST.tif   per-step, 1=sunlit 0=shade
  data/processed/shade/{tag}/shadow_fraction_on_YYYYMMDD.tif  UMEP daily mean (fallback)
UMEP's aggregate averages ALL daylight steps (sun altitude > 0), not 09-17, so
--source auto prefers per-step rasters filtered to the window and labels any
fallback as window=daylight_all.

Buried policy (same as SVF F): a point flagged buried_{res} in observers is NaN
under policy 'nan_buried' (headline); 'all_points' keeps the raw pixel (S-like).
Nothing is dropped: every point x resolution row is written.
Raw data and DSMs are read-only. Writes tables/shade_*.csv and figures/shade/.
"""
from __future__ import annotations
import argparse, csv, json, re, shutil, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import rasterio
from rasterio.transform import from_origin

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT))
STEP_RE = re.compile(r'^Shadow_(\d{8})_(\d{4})_LST\.tif$')
FRAC_RE = re.compile(r'^shadow_fraction_on_(\d{8})\.tif$')
POLICIES = ('nan_buried', 'all_points')


def res_label(r):  # 0.5 -> '0p5', 1 -> '1' (observers column suffix)
    return f'{r:g}'.replace('.', 'p')


# Rank/Spearman copied from scripts/rq_screening_stats.py (average ties) so SVF and shade match.
def rank(v):
    o = sorted(range(len(v)), key=lambda i: v[i]); rk = [0.0] * len(v); i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
            j += 1
        for k in range(i, j + 1):
            rk[o[k]] = (i + j) / 2 + 1
        i = j + 1
    return rk


def spearman(a, b):
    ra, rb = rank(a), rank(b); n = len(a); ma, mb = sum(ra) / n, sum(rb) / n
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb)) ** 0.5
    return num / den if den else float('nan')


def read_valid(path):
    with rasterio.open(path) as src:
        a = src.read(1).astype('float64'); nd = src.nodata
        if nd is not None:
            a[a == nd] = np.nan
        return a, src.transform


def sunlit_grid(folder, cfg, source):
    """Return (sunlit-fraction grid, transform, used_source, window_label, n_steps)."""
    folder = Path(folder); day = cfg['date'].replace('-', '')
    t0, t1 = (int(t.replace(':', '')) for t in cfg['window_local'])
    steps = sorted(p for p in folder.glob('Shadow_*_LST.tif')
                   if (m := STEP_RE.match(p.name)) and m.group(1) == day and t0 <= int(m.group(2)) <= t1)
    if source in ('auto', 'steps') and steps:
        grids = [read_valid(p) for p in steps]
        stack = np.stack([g for g, _ in grids])
        return np.mean(stack, axis=0), grids[0][1], 'steps', f"{cfg['window_local'][0]}-{cfg['window_local'][1]}", len(steps)
    if source == 'steps':
        raise FileNotFoundError(f'no Shadow_{day}_HHMM_LST.tif in window under {folder}')
    frac = folder / f'shadow_fraction_on_{day}.tif'
    if not frac.exists():
        raise FileNotFoundError(f'neither per-step rasters nor {frac.name} in {folder}')
    g, t = read_valid(frac)
    return g, t, 'fraction', 'daylight_all', ''


def sample(grid, transform, x, y, window=1):
    col, row = ~transform * (x, y); r, c = int(np.floor(row)), int(np.floor(col)); h = window // 2
    if not (0 <= r < grid.shape[0] and 0 <= c < grid.shape[1]):
        return float('nan')
    block = grid[max(r - h, 0):r + h + 1, max(c - h, 0):c + h + 1]
    return float(np.nanmean(block)) if np.isfinite(block).any() else float('nan')


def core_mean(grid, transform, dsm_path, bounds):
    g = grid.copy()
    if dsm_path and Path(dsm_path).exists():
        dsm, _ = read_valid(dsm_path)
        if dsm.shape == g.shape:
            g[~np.isfinite(dsm)] = np.nan
    w, s, e, n = bounds
    c0, r0 = ~transform * (w, n); c1, r1 = ~transform * (e, s)
    sub = g[max(int(np.floor(r0)), 0):int(np.ceil(r1)), max(int(np.floor(c0)), 0):int(np.ceil(c1))]
    return float(np.nanmean(sub))


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def topk_overlap(ids, ref, val, k, low):
    pick = lambda d: set(sorted(ids, key=lambda i: d[i], reverse=not low)[:k])
    return len(pick(ref) & pick(val))


def run(cfg, shade_root, points_csv, dsm_tmpl, core_bounds, out_tables, out_fig, source):
    pts = list(csv.DictReader(open(points_csv)))
    pts = [p for p in pts if p['point_id'].startswith('B_')]
    assert len(pts) == 15, f'expected 15 B points, got {len(pts)}'
    resolutions = cfg['resolutions_m']; tags = cfg['resolution_tags']; ref_r = cfg['reference_res_m']
    point_rows, domain, meta = [], {}, {}
    for r in resolutions:
        tag = tags[f'{r:g}']
        grid, tr, used, win, nsteps = sunlit_grid(Path(shade_root) / tag, cfg, source)
        domain[r] = core_mean(grid, tr, dsm_tmpl.format(tag=tag) if dsm_tmpl else None, core_bounds)
        meta[r] = (used, win, nsteps)
        for p in pts:
            x, y = float(p['x']), float(p['y'])
            buried = str(p[cfg['buried_column'].format(res_label=res_label(r))]).lower() == 'true'
            raw = sample(grid, tr, x, y); m3 = sample(grid, tr, x, y, 3)
            point_rows.append(dict(point_id=p['point_id'], **{'class': p['point_id'].split('_')[1]},
                                   res_m=r, source=used, window=win, n_steps=nsteps, buried=buried,
                                   sunlit_raw=raw, sunlit_3x3_raw=m3,
                                   sunlit=float('nan') if buried else raw,
                                   sunlit_3x3=float('nan') if buried else m3))
    metrics = []
    k = cfg['top_k']; kmin = cfg['top_k_min_valid']
    for policy in POLICIES:
        col = 'sunlit' if policy == 'nan_buried' else 'sunlit_raw'
        for sampling, c in (('point', col), ('3x3', col.replace('sunlit', 'sunlit_3x3'))):
            ref = {q['point_id']: q[c] for q in point_rows if q['res_m'] == ref_r}
            for r in resolutions:
                val = {q['point_id']: q[c] for q in point_rows if q['res_m'] == r}
                ids = [i for i in ref if np.isfinite(ref[i]) and np.isfinite(val[i])]
                d = np.array([val[i] - ref[i] for i in ids]); n = len(ids)
                rho = spearman([ref[i] for i in ids], [val[i] for i in ids]) if n >= 3 else float('nan')
                ok = n >= kmin
                metrics.append(dict(
                    policy=policy, sampling=sampling, res_m=r, source=meta[r][0], window=meta[r][1],
                    n_valid=n, n_total=len(ref), n_nan=len(ref) - n,
                    rmse=float(np.sqrt(np.mean(d ** 2))) if n else float('nan'),
                    mae=float(np.mean(np.abs(d))) if n else float('nan'),
                    bias=float(np.mean(d)) if n else float('nan'),
                    spearman_rho=rho, rho_status='defined' if n >= 3 and np.isfinite(rho) else 'undefined',
                    top5_most_shaded=f'{topk_overlap(ids, ref, val, k, True)}/{k}' if ok else '',
                    top5_least_shaded=f'{topk_overlap(ids, ref, val, k, False)}/{k}' if ok else '',
                    domain_mean_sunlit=domain[r],
                    domain_pct_diff_vs_ref=100 * (domain[r] - domain[ref_r]) / domain[ref_r]))
    write_csv(Path(out_tables) / Path(cfg['outputs']['points_csv']).name, point_rows)
    write_csv(Path(out_tables) / Path(cfg['outputs']['metrics_csv']).name, metrics)
    figure(metrics, resolutions, Path(out_fig))
    return point_rows, metrics


def figure(metrics, resolutions, out_dir):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    try:
        from make_context_maps import PALETTE
        colours = {'nan_buried': PALETTE['B_narrow'], 'all_points': PALETTE['B_open']}
    except Exception:
        colours = {'nan_buried': '#9C8DC1', 'all_points': '#8DB596'}
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'savefig.facecolor': 'white'})
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5))
    xs = np.arange(len(resolutions))
    for pol, lab in (('nan_buried', 'buried = NaN (headline)'), ('all_points', 'all 15 points')):
        rows = [m for m in metrics if m['policy'] == pol and m['sampling'] == 'point']
        rho = [m['spearman_rho'] for m in rows]
        a1.plot(xs, rho, 'o-', color=colours[pol], label=lab)
        for x, m in zip(xs, rows):
            a1.annotate(f"n={m['n_valid']}", (x, m['spearman_rho'] if np.isfinite(m['spearman_rho']) else -0.95),
                        textcoords='offset points', xytext=(0, 7 if pol == 'all_points' else -13),
                        ha='center', fontsize=7, color=colours[pol])
    dom = [m['domain_pct_diff_vs_ref'] for m in metrics if m['policy'] == 'nan_buried' and m['sampling'] == 'point']
    a2.bar(xs, dom, color='#777777', width=0.5)
    for a, t, yl in ((a1, 'Point ranking vs 0.5 m (Spearman ρ)', 'Spearman ρ'),
                     (a2, 'Core-domain mean sunlit fraction vs 0.5 m', 'Difference (%)')):
        a.set_xticks(xs, [f'{r:g} m' for r in resolutions]); a.set_xlabel('DSM resolution')
        a.set_title(t, fontweight='bold'); a.set_ylabel(yl); a.axhline(0, color='k', lw=.6)
        a.spines[['top', 'right']].set_visible(False)
    a1.set_ylim(-1.05, 1.1); a1.legend(frameon=False, loc='lower left')
    out_dir.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(); fig.savefig(out_dir / 'shade_panel.png', dpi=200); fig.savefig(out_dir / 'shade_panel.pdf')
    plt.close(fig)


def selftest(cfg, points_csv, core_bounds):
    """Synthetic UMEP-like rasters on the real 990 m grid; nothing touches the repo."""
    tmp = Path(tempfile.mkdtemp(prefix='shade_selftest_'))
    spec = json.loads((ROOT / 'config/domain_spec.json').read_text()); x0, y0 = spec['origin']
    rng = np.random.default_rng(0); day = cfg['date'].replace('-', '')
    for r in cfg['resolutions_m']:
        tag = cfg['resolution_tags'][f'{r:g}']; n = int(round(990 / r)); d = tmp / tag; d.mkdir(parents=True)
        yy, xx = np.mgrid[0:n, 0:n] * r
        base = 0.5 + 0.4 * np.sin(xx / 60) * np.cos(yy / 45)
        prof = dict(driver='GTiff', height=n, width=n, count=1, dtype='float32', crs='EPSG:2326',
                    transform=from_origin(x0, y0, r, r), nodata=-9999)
        steps = []
        for minute in range(0, 1440, 30):  # UMEP writes only sun-up steps; emulate 06:00-18:30
            hhmm = f'{minute // 60:02d}{minute % 60:02d}'
            if not 600 <= int(hhmm) <= 1830:
                continue
            noise = rng.normal(0, 0.02 * r ** 0.5, (n, n))
            sh = (rng.random((n, n)) < np.clip(base + noise, 0, 1)).astype('float32')  # 1 = sunlit
            with rasterio.open(d / f'Shadow_{day}_{hhmm}_LST.tif', 'w', **prof) as dst:
                dst.write(sh, 1)
            steps.append(sh)
        with rasterio.open(d / f'shadow_fraction_on_{day}.tif', 'w', **prof) as dst:
            dst.write(np.mean(steps, axis=0).astype('float32'), 1)
    results = {}
    for src in ('steps', 'fraction'):
        pr, mt = run(cfg, tmp, points_csv, None, core_bounds, tmp / f'out_{src}', tmp / f'out_{src}/fig', src)
        head = {m['res_m']: m for m in mt if m['policy'] == 'nan_buried' and m['sampling'] == 'point'}
        allp = {m['res_m']: m for m in mt if m['policy'] == 'all_points' and m['sampling'] == 'point'}
        assert len(pr) == 60, 'every point x resolution row kept'
        assert [head[r]['n_valid'] for r in cfg['resolutions_m']] == [15, 12, 4, 0], 'buried 0/3/11/15 -> NaN'
        assert all(allp[r]['n_valid'] == 15 for r in cfg['resolutions_m'])
        assert head[0.5]['rmse'] == 0 and abs(head[0.5]['spearman_rho'] - 1) < 1e-12
        assert head[30]['rho_status'] == 'undefined' and head[5]['top5_most_shaded'] == ''
        assert all(0 <= q['sunlit_raw'] <= 1 for q in pr)
        assert (tmp / f'out_{src}/fig/shade_panel.png').exists()
        if src == 'steps':
            assert {q['n_steps'] for q in pr} == {cfg['expected_steps_in_window']}, 'window filter 09:00-17:00'
        else:
            assert {q['window'] for q in pr} == {'daylight_all'}
        results[src] = allp
    shutil.rmtree(tmp)  # ~400 MB of synthetic rasters
    print('SELFTEST PASS (temp rasters removed)')
    for r, m in results['steps'].items():
        print(f"  all_points {r:g} m: n={m['n_valid']} rmse={m['rmse']:.3f} rho={m['spearman_rho']:.2f} "
              f"top5 shaded {m['top5_most_shaded']} domain {m['domain_pct_diff_vs_ref']:+.1f}%")


# ---------------------------------------------------------------------------
# v2 (added): observer relocation + bootstrap CIs on Spearman rho.
# Outdoor cell = same rule as src/pre_svf.observers(): an observer 1.5 m above
# ground is buried when DSM > ground + 1.5, so a cell is outdoor when
# DSM_r - DTM_r <= 1.5, with DTM_r = P5 block_mean of dtm_0p5m (valid-only).
OBS_H = 1.5
N_BOOT = 10_000
SEED = 20260621


def outdoor_mask(dsm, dtm):
    return np.isfinite(dsm) & np.isfinite(dtm) & (dsm - dtm <= OBS_H)


def relocate(x, y, outdoor, transform, radius):
    """Nearest outdoor cell centre within radius (m) of (x, y); ties -> lowest row, col."""
    rr, cc = np.nonzero(outdoor)
    if rr.size == 0:
        return float('nan'), float('nan'), float('nan'), -1, -1
    xs, ys = transform * (cc + 0.5, rr + 0.5)
    d = np.hypot(np.asarray(xs) - x, np.asarray(ys) - y)
    i = int(np.argmin(d))
    if d[i] > radius:
        return float('nan'), float('nan'), float('nan'), -1, -1
    return float(xs[i]), float(ys[i]), float(d[i]), int(rr[i]), int(cc[i])


def relocation_table(cfg, pts, dsm_tmpl, dtm_path, radius):
    from src.p5_block_mean import block_mean
    dtm05, tr05 = read_valid(dtm_path)
    rows = []
    for r in cfg['resolutions_m']:
        tag = cfg['resolution_tags'][f'{r:g}']
        dsm, tr = read_valid(dsm_tmpl.format(tag=tag))
        dtm = dtm05 if r == 0.5 else block_mean(dtm05, tr05, r)['z']
        assert dtm.shape == dsm.shape
        out = outdoor_mask(dsm, dtm)
        for p in pts:
            x, y = float(p['x']), float(p['y'])
            buried = str(p[cfg['buried_column'].format(res_label=res_label(r))]).lower() == 'true'
            if buried:
                nx, ny, dist, row, col = relocate(x, y, out, tr, radius)
                status = 'moved' if np.isfinite(dist) else f'no_outdoor_within_{radius:g}m'
            else:
                nx, ny, dist, status = x, y, 0.0, 'not_buried'
            rows.append(dict(point_id=p['point_id'], res_m=r, buried=buried, status=status,
                             displacement_m=dist, x_old=x, y_old=y, x_new=nx, y_new=ny))
    return rows


def score(ref, val, cfg):
    """Same metric definitions as run(); returns dict plus valid id list."""
    k, kmin = cfg['top_k'], cfg['top_k_min_valid']
    ids = [i for i in ref if np.isfinite(ref[i]) and np.isfinite(val[i])]
    d = np.array([val[i] - ref[i] for i in ids]); n = len(ids); ok = n >= kmin
    rho = spearman([ref[i] for i in ids], [val[i] for i in ids]) if n >= 3 else float('nan')
    m = dict(n_valid=n, n_total=len(ref), n_nan=len(ref) - n,
             rmse=float(np.sqrt(np.mean(d ** 2))) if n else float('nan'),
             mae=float(np.mean(np.abs(d))) if n else float('nan'),
             bias=float(np.mean(d)) if n else float('nan'),
             spearman_rho=rho, rho_status='defined' if n >= 3 and np.isfinite(rho) else 'undefined',
             top5_most_shaded=f'{topk_overlap(ids, ref, val, k, True)}/{k}' if ok else '',
             top5_least_shaded=f'{topk_overlap(ids, ref, val, k, False)}/{k}' if ok else '')
    m.update(boot_ci([ref[i] for i in ids], [val[i] for i in ids]))
    return m


def boot_ci(a, b, n_boot=N_BOOT, seed=SEED):
    """Percentile 95% CI of Spearman rho, resampling points with replacement (fixed seed)."""
    n = len(a)
    if n < 3:
        return dict(rho_ci_low=float('nan'), rho_ci_high=float('nan'), n_boot_finite=0, ci_note='undefined (n<3)')
    a, b = np.asarray(a, float), np.asarray(b, float)
    idx = np.random.default_rng(seed).integers(0, n, (n_boot, n))
    rhos = np.array([spearman(list(a[j]), list(b[j])) for j in idx])
    rhos = rhos[np.isfinite(rhos)]
    lo, hi = (np.percentile(rhos, [2.5, 97.5]) if rhos.size else (float('nan'),) * 2)
    note = 'n<5: CI not meaningful' if n < 5 else ('n<10: wide' if n < 10 else '')
    return dict(rho_ci_low=float(lo), rho_ci_high=float(hi), n_boot_finite=int(rhos.size), ci_note=note)


def run_v2(cfg, shade_root, points_csv, dsm_tmpl, dtm_path, core_bounds, out_tables, out_fig, source,
           radius, svf_points=None, svf_dir=None):
    pts = [p for p in csv.DictReader(open(points_csv)) if p['point_id'].startswith('B_')]
    tmp = Path(tempfile.mkdtemp(prefix='shade_v1_'))
    try:  # reuse run() unchanged for the v1 policies
        point_rows, v1 = run(cfg, shade_root, points_csv, dsm_tmpl, core_bounds, tmp, tmp, source)
    finally:
        shutil.rmtree(tmp)
    reloc = relocation_table(cfg, pts, dsm_tmpl, dtm_path, radius)
    R = {(q['point_id'], q['res_m']): q for q in reloc}
    for r in cfg['resolutions_m']:
        grid, tr, *_ = sunlit_grid(Path(shade_root) / cfg['resolution_tags'][f'{r:g}'], cfg, source)
        for q in point_rows:
            if q['res_m'] == r:
                rl = R[q['point_id'], r]; ok = np.isfinite(rl['displacement_m'])
                q['displacement_m'] = rl['displacement_m']
                q['sunlit_reloc'] = sample(grid, tr, rl['x_new'], rl['y_new']) if ok else float('nan')
                q['sunlit_3x3_reloc'] = sample(grid, tr, rl['x_new'], rl['y_new'], 3) if ok else float('nan')
    dom = {m['res_m']: (m['domain_mean_sunlit'], m['domain_pct_diff_vs_ref']) for m in v1}
    ref_r = cfg['reference_res_m']; metrics = []
    cols = {'nan_buried': ('sunlit', 'sunlit_3x3'), 'all_points': ('sunlit_raw', 'sunlit_3x3_raw'),
            'relocated': ('sunlit_reloc', 'sunlit_3x3_reloc')}
    for policy, (cp, c3) in cols.items():
        for sampling, c in (('point', cp), ('3x3', c3)):
            ref = {q['point_id']: q[c] for q in point_rows if q['res_m'] == ref_r}
            for r in cfg['resolutions_m']:
                val = {q['point_id']: q[c] for q in point_rows if q['res_m'] == r}
                disp = [R[i, r]['displacement_m'] for i in ref if R[i, r]['status'] == 'moved']
                m = dict(policy=policy, sampling=sampling, res_m=r, **score(ref, val, cfg),
                         domain_mean_sunlit=dom[r][0], domain_pct_diff_vs_ref=dom[r][1],
                         n_moved=len(disp), n_unrelocatable=sum(R[i, r]['status'].startswith('no_') for i in ref),
                         disp_median_m=float(np.median(disp)) if disp else float('nan'),
                         disp_max_m=float(np.max(disp)) if disp else float('nan'))
                metrics.append(m)
    for o in v1:  # v2 must reproduce v1 exactly for the shared policies
        m = next(x for x in metrics if (x['policy'], x['sampling'], x['res_m']) == (o['policy'], o['sampling'], o['res_m']))
        for key in ('n_valid', 'rmse', 'spearman_rho', 'top5_most_shaded', 'top5_least_shaded'):
            assert m[key] == o[key] or (isinstance(o[key], float) and np.isnan(o[key]) and np.isnan(m[key])), key
    out_tables = Path(out_tables)
    write_csv(out_tables / 'shade_points_v2.csv', point_rows)
    write_csv(out_tables / 'shade_metrics_v2.csv', metrics)
    write_csv(out_tables / 'observer_relocation.csv', reloc)
    svf = svf_ci(cfg, svf_points, svf_dir, R) if svf_points and Path(svf_points).exists() else []
    if svf:
        write_csv(out_tables / 'svf_metrics_ci.csv', svf)
    figure_v2(metrics, cfg['resolutions_m'], Path(out_fig))
    return metrics, reloc, svf


def svf_ci(cfg, svf_points, svf_dir, R):
    """S/F SVF metrics + CIs from existing per-point values; S relocated read from S_full_{1,5,30}.npy
    (full-domain surface SVF, same grid as dsm_{tag}.tif). F relocated would need new horizon runs: skipped."""
    rows = list(csv.DictReader(open(svf_points))); ref_r = cfg['reference_res_m']
    spec = json.loads((Path(svf_dir) / 'input_info.json').read_text())['rasters'] if svf_dir else None
    out = []
    for scen, policies in (('S', ('all_points', 'nan_buried', 'relocated')), ('F', ('nan_buried',))):
        for policy in policies:
            vals = {}
            for r in cfg['resolutions_m']:
                v = {}
                for q in rows:
                    if q['scenario'] != scen or float(q['res_m']) != r:
                        continue
                    s, b = float(q['svf']), q['buried'] == 'True'
                    if policy == 'nan_buried' and b:
                        s = float('nan')
                    if policy == 'relocated' and b:
                        rl = R[q['point_id'], r]; s = float('nan')
                        if spec and np.isfinite(rl['displacement_m']):
                            tok = res_label(r); o = spec[tok]['origin']
                            full = np.load(Path(svf_dir) / f'S_full_{tok}.npy', mmap_mode='r')
                            s = float(full[int((o[1] - rl['y_new']) // r), int((rl['x_new'] - o[0]) // r)])
                    v[q['point_id']] = s
                vals[r] = v
            for r in cfg['resolutions_m']:
                m = score(vals[ref_r], vals[r], cfg)
                out.append(dict(scenario=scen, policy=policy, sampling='point', res_m=r,
                                **{k: m[k] for k in ('n_valid', 'rmse', 'mae', 'bias', 'spearman_rho',
                                                     'rho_ci_low', 'rho_ci_high', 'n_boot_finite', 'ci_note')}))
    return out


def figure_v2(metrics, resolutions, out_dir):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    try:
        from make_context_maps import PALETTE
        col = {'nan_buried': PALETTE['B_narrow'], 'all_points': PALETTE['B_open'], 'relocated': PALETTE['B_contrast']}
    except Exception:
        col = {'nan_buried': '#9C8DC1', 'all_points': '#8DB596', 'relocated': '#C77D9B'}
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'savefig.facecolor': 'white'})
    fig, ax = plt.subplots(figsize=(12, 5)); xs = np.arange(len(resolutions))
    for j, pol in enumerate(('nan_buried', 'all_points', 'relocated')):
        rows = [m for m in metrics if m['policy'] == pol and m['sampling'] == 'point']
        x = xs + (j - 1) * 0.08
        rho = np.array([m['spearman_rho'] for m in rows])
        lo = np.array([m['rho_ci_low'] for m in rows]); hi = np.array([m['rho_ci_high'] for m in rows])
        ax.errorbar(x, rho, yerr=[rho - lo, hi - rho], fmt='o-', color=col[pol], capsize=3, label=pol)
        for xi, m in zip(x, rows):
            if np.isfinite(m['spearman_rho']):
                ax.annotate(f"n={m['n_valid']}", (xi, m['spearman_rho']), textcoords='offset points',
                            xytext=(6, 0), fontsize=7, color=col[pol])
    ax.set_xticks(xs, [f'{r:g} m' for r in resolutions]); ax.set_xlabel('DSM resolution')
    ax.set_ylabel('Spearman ρ vs 0.5 m (95% bootstrap CI)'); ax.axhline(0, color='k', lw=.6)
    ax.set_ylim(-1.05, 1.1); ax.legend(frameon=False, loc='lower left'); ax.spines[['top', 'right']].set_visible(False)
    ax.set_title('Sunlit-fraction ranking: observer policy x resolution', fontweight='bold')
    out_dir.mkdir(parents=True, exist_ok=True); fig.tight_layout()
    fig.savefig(out_dir / 'shade_panel_v2.png', dpi=200); fig.savefig(out_dir / 'shade_panel_v2.pdf'); plt.close(fig)


def selftest_v2(cfg, points_csv, core_bounds):
    from rasterio.transform import from_origin as fo
    # 1) toy relocation: 1 m grid, building everywhere except one column 3 cells east
    tr = fo(0, 10, 1, 1); out = np.zeros((10, 10), bool); out[:, 7] = True
    nx, ny, d, *_ = relocate(4.5, 5.5, out, tr, 30)
    assert (nx, ny, d) == (7.5, 5.5, 3.0)
    assert np.isnan(relocate(4.5, 5.5, out, tr, 2)[2]), 'radius respected'
    # 2) bootstrap: perfect monotone -> [1, 1]; reproducible with seed; n<5 flagged
    assert boot_ci(list(range(15)), list(range(15)))['rho_ci_low'] == 1.0
    a, b = list(np.random.default_rng(1).random(15)), list(np.random.default_rng(2).random(15))
    assert boot_ci(a, b) == boot_ci(a, b)
    assert boot_ci([1, 2, 3, 4], [1, 3, 2, 4])['ci_note'].startswith('n<5')
    # 3) end-to-end on synthetic shade + DSM/DTM (street grid) on the real 990 m domain
    tmp = Path(tempfile.mkdtemp(prefix='shade_selftest_v2_'))
    try:
        spec = json.loads((ROOT / 'config/domain_spec.json').read_text()); x0, y0 = spec['origin']
        rng = np.random.default_rng(0); day = cfg['date'].replace('-', '')
        n05 = 1980; yy, xx = np.mgrid[0:n05, 0:n05] * 0.5
        dtm = np.zeros((n05, n05), 'float32'); dsm = np.where((xx % 40 < 30) & (yy % 40 < 30), 25, 0).astype('float32')
        prof = lambda n, r: dict(driver='GTiff', height=n, width=n, count=1, dtype='float32', crs='EPSG:2326',
                                 transform=from_origin(x0, y0, r, r), nodata=-9999)
        with rasterio.open(tmp / 'dtm.tif', 'w', **prof(n05, 0.5)) as dst:
            dst.write(dtm, 1)
        from src.p5_block_mean import block_mean
        for r in cfg['resolutions_m']:
            tag = cfg['resolution_tags'][f'{r:g}']; n = int(round(990 / r)); d = tmp / tag; d.mkdir()
            z = dsm if r == 0.5 else block_mean(dsm.astype(float), from_origin(x0, y0, .5, .5), r)['z'].astype('float32')
            with rasterio.open(tmp / f'dsm_{tag}.tif', 'w', **prof(n, r)) as dst:
                dst.write(z, 1)
            for hhmm in ('0900', '1300', '1700'):
                sh = (rng.random((n, n)) < 0.5).astype('float32')
                with rasterio.open(d / f'Shadow_{day}_{hhmm}_LST.tif', 'w', **prof(n, r)) as dst:
                    dst.write(sh, 1)
        mt, rl, _ = run_v2(cfg, tmp, points_csv, str(tmp / 'dsm_{tag}.tif'), tmp / 'dtm.tif', core_bounds,
                           tmp / 'out', tmp / 'out', 'steps', 30.0)
        assert len(rl) == 60 and all(q['displacement_m'] == 0 for q in rl if not q['buried'])
        assert all(q['displacement_m'] <= 30 or np.isnan(q['displacement_m']) for q in rl)
        assert {m['policy'] for m in mt} == {'nan_buried', 'all_points', 'relocated'}
        assert all(k in mt[0] for k in ('rho_ci_low', 'rho_ci_high'))
        assert (tmp / 'out/shade_metrics_v2.csv').exists() and (tmp / 'out/shade_panel_v2.png').exists()
    finally:
        shutil.rmtree(tmp)
    print('SELFTEST v2 PASS (relocation, bootstrap, end-to-end; temp removed)')


# ---------------------------------------------------------------------------
# v3 (added): decision regret + targeted-upgrade (hybrid DSM) scoring.
# Regret (k = top_k): benefit B_i is taken from the 0.5 m reference.
#   primary   'most_shaded':  B = 1 - sunlit_ref; a model chooses its k most-shaded points
#   secondary 'least_shaded': B = sunlit_ref;     a model chooses its k least-shaded points
#   regret_% = 100 * (sum B over reference-best k - sum B over model-chosen k) / sum B over best k
# Ties: stable sort on point_id. Withheld ('') when fewer than top_k_min_valid valid pairs,
# exactly like the top-5 overlap.


def regret_pct(ids, ref, val, k, mode):
    ids = sorted(ids)
    if mode == 'most_shaded':
        B = {i: 1 - ref[i] for i in ids}; key = lambda d: (lambda i: 1 - d[i])
    else:
        B = {i: ref[i] for i in ids}; key = lambda d: (lambda i: d[i])
    best = sorted(ids, key=key(ref), reverse=True)[:k]
    chosen = sorted(ids, key=key(val), reverse=True)[:k]
    sb = sum(B[i] for i in best); sc = sum(B[i] for i in chosen)
    return 100 * (sb - sc) / sb if sb else float('nan')


def regret_rows(point_rows, ref_r, resolutions, cols, cfg, label):
    k, kmin = cfg['top_k'], cfg['top_k_min_valid']; out = []
    for policy, c in cols.items():
        ref = {q['point_id']: float(q[c]) for q in point_rows if float(q['res_m']) == ref_r}
        for r in resolutions:
            val = {q['point_id']: float(q[c]) for q in point_rows if float(q['res_m']) == r}
            ids = [i for i in ref if np.isfinite(ref[i]) and i in val and np.isfinite(val[i])]
            ok = len(ids) >= kmin
            out.append(dict(season=label, policy=policy, res_m=r, n_valid=len(ids),
                            regret_most_shaded_pct=regret_pct(ids, ref, val, k, 'most_shaded') if ok else '',
                            regret_least_shaded_pct=regret_pct(ids, ref, val, k, 'least_shaded') if ok else '',
                            top5_most_shaded=f'{topk_overlap(ids, ref, val, k, True)}/{k}' if ok else ''))
    return out


def regret_existing(cfg):
    """Regret from the committed point tables only (no rasters needed)."""
    rows = []
    for label, path, cols in (
            ('June', 'tables/shade_points_v2.csv', {'all_points': 'sunlit_raw', 'nan_buried': 'sunlit', 'relocated': 'sunlit_reloc'}),
            ('December', 'tables/shade_dec_points.csv', {'all_points': 'sunlit_raw', 'nan_buried': 'sunlit'})):
        pr = list(csv.DictReader(open(ROOT / path)))
        rows += regret_rows(pr, cfg['reference_res_m'], cfg['resolutions_m'], cols, cfg, label)
    write_csv(ROOT / 'tables/regret_existing.csv', rows)
    return rows


def hybrid_scores(cfg, hcfg, shade_root, points_csv, core_bounds, source='steps', summary_csv=None):
    """Score a (5 m native and 5 m on the 0.5 m grid), b (0.5 m) and c (hybrid 5/10/20%)."""
    pts = [p for p in csv.DictReader(open(points_csv)) if p['point_id'].startswith('B_')]
    assert len(pts) == 15
    summ = {r['tag']: r for r in csv.DictReader(open(summary_csv))} if summary_csv else {}
    area_dom = float(next(iter(summ.values()))['domain_area_km2']) if summ else 0.9801
    models = [('b', '0p5m', 'pre_svf', 0.5), ('a', '5m', 'pre_svf', 5)] + \
             [('a' if t == 'hybrid_00pct' else 'c', t, 'hybrid', 0.5) for t in hcfg['tags'].values()]
    vals, dom = {}, {}
    for strat, tag, kind, r in models:
        folder = Path(shade_root) / tag
        grid, tr, used, win, nsteps = sunlit_grid(folder, cfg, source)
        assert nsteps == cfg['expected_steps_in_window'], (tag, nsteps)
        dsm_path = (ROOT / cfg['dsm_inputs'].format(tag=tag)) if kind == 'pre_svf' else folder / hcfg['dsm_name'].format(tag=tag)
        dsm, dtr = read_valid(dsm_path)
        dom[tag] = core_mean(grid, tr, dsm_path, core_bounds)
        v = {}
        for p in pts:
            x, y = float(p['x']), float(p['y'])
            rr, cc = rasterio.transform.rowcol(dtr, x, y)
            buried = bool(dsm[rr, cc] > float(p['z_obs']))
            if kind == 'pre_svf':
                assert buried == (str(p[cfg['buried_column'].format(res_label=res_label(r))]).lower() == 'true')
            raw = sample(grid, tr, x, y)
            v[p['point_id']] = dict(raw=raw, nb=float('nan') if buried else raw, buried=buried)
        vals[tag] = (strat, v)
    pr = hcfg['prices_illustrative']; k = cfg['top_k']; kmin = cfg['top_k_min_valid']
    out = []
    for policy, key in (('all_points', 'raw'), ('nan_buried', 'nb')):
        ref = {i: d[key] for i, d in vals['0p5m'][1].items()}
        for tag, (strat, v) in vals.items():
            val = {i: d[key] for i, d in v.items()}
            ids = [i for i in ref if np.isfinite(ref[i]) and np.isfinite(val[i])]; ok = len(ids) >= kmin
            m = score(ref, val, cfg)
            if tag == '0p5m':
                area = area_dom
            elif tag == '5m':
                area = 0.0
            else:
                area = float(summ[tag]['upgraded_area_km2']) if summ else float('nan')
            mi2 = area / pr['km2_per_mi2']
            out.append(dict(policy=policy, strategy=strat, model=tag,
                            upgraded_share_pct=100 * area / area_dom, upgraded_area_km2=area,
                            n_buried=sum(d['buried'] for d in v.values()),
                            n_valid=m['n_valid'], spearman_rho=m['spearman_rho'],
                            rho_ci_low=m['rho_ci_low'], rho_ci_high=m['rho_ci_high'], ci_note=m['ci_note'],
                            rmse=m['rmse'], bias=m['bias'],
                            top5_most_shaded=m['top5_most_shaded'], top5_least_shaded=m['top5_least_shaded'],
                            regret_most_shaded_pct=regret_pct(ids, ref, val, k, 'most_shaded') if ok else '',
                            regret_least_shaded_pct=regret_pct(ids, ref, val, k, 'least_shaded') if ok else '',
                            domain_mean_sunlit=dom[tag],
                            domain_pct_diff_vs_ref=100 * (dom[tag] - dom['0p5m']) / dom['0p5m'],
                            cost_eur_vexcel_5p5cm=area * pr['vexcel_up42_5p5cm_eur_per_km2'],
                            cost_eur_vexcel_15cm=area * pr['vexcel_up42_15cm_eur_per_km2'],
                            cost_usd_usgs_ql1=mi2 * pr['usgs_neea_ql1_usd_per_mi2_fy2011'],
                            cost_usd_usgs_ql2=mi2 * pr['usgs_neea_ql2_usd_per_mi2_fy2011'],
                            price_note='illustrative'))
    return out


def selftest_v3(cfg):
    ids = [f'P{i:02d}' for i in range(15)]
    ref = {i: j / 14 for j, i in enumerate(ids)}
    assert regret_pct(ids, ref, ref, 5, 'most_shaded') == 0 and regret_pct(ids, ref, ref, 5, 'least_shaded') == 0
    inv = {i: 1 - ref[i] for i in ids}  # fully reversed ranking
    best = sum(1 - ref[i] for i in ids[:5]); worst = sum(1 - ref[i] for i in ids[-5:])
    assert abs(regret_pct(ids, ref, inv, 5, 'most_shaded') - 100 * (best - worst) / best) < 1e-12
    assert regret_pct(ids, ref, inv, 5, 'least_shaded') > 0
    rows = [dict(point_id=i, res_m=r, s=ref[i] if r == 0.5 else inv[i]) for r in (0.5, 5) for i in ids]
    out = regret_rows(rows, 0.5, [0.5, 5], {'p': 's'}, cfg, 'test')
    assert out[0]['regret_most_shaded_pct'] == 0 and out[1]['top5_most_shaded'] == '0/5'
    few = [dict(point_id=i, res_m=r, s=ref[i] if (r == 0.5 or j < 4) else float('nan')) for r in (0.5, 5) for j, i in enumerate(ids)]
    assert regret_rows(few, 0.5, [5], {'p': 's'}, cfg, 't')[0]['regret_most_shaded_pct'] == '', 'withheld below kmin'
    print('SELFTEST v3 PASS (regret)')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--config', default=ROOT / 'config/shade_run_config.json', type=Path)
    ap.add_argument('--source', choices=('auto', 'steps', 'fraction'), default='auto')
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--v2', action='store_true', help='add relocated policy + bootstrap CIs; writes *_v2 tables')
    ap.add_argument('--radius', type=float, default=30.0, help='relocation search radius (m)')
    ap.add_argument('--regret-existing', action='store_true', help='regret from committed June/Dec point tables')
    ap.add_argument('--hybrid', action='store_true', help='score a/b/c targeted-upgrade runs; writes tables/hybrid_metrics.csv')
    a = ap.parse_args()
    cfg = json.loads(a.config.read_text())
    core = json.loads((ROOT / 'config/domain_spec.json').read_text())['core_bounds']
    pts = ROOT / cfg['points']
    if a.selftest:
        selftest(cfg, pts, core); selftest_v2(cfg, pts, core); return selftest_v3(cfg)
    if a.regret_existing:
        for m in regret_existing(cfg):
            print(f"{m['season']:<8} {m['policy']:<10} {m['res_m']:>4g} m n={m['n_valid']:>2} "
                  f"regret most-shaded={m['regret_most_shaded_pct'] if m['regret_most_shaded_pct'] == '' else round(m['regret_most_shaded_pct'], 1)} "
                  f"least-shaded={m['regret_least_shaded_pct'] if m['regret_least_shaded_pct'] == '' else round(m['regret_least_shaded_pct'], 1)} top5 {m['top5_most_shaded']}")
        return
    if a.hybrid:
        hcfg = json.loads((ROOT / 'config/hybrid_upgrade_config.json').read_text())
        out = hybrid_scores(cfg, hcfg, ROOT / 'data/processed/shade', pts, core, 'steps',
                            ROOT / 'tables/hybrid_upgrade_summary.csv')
        write_csv(ROOT / 'tables/hybrid_metrics.csv', out)
        for m in out:
            print(f"{m['policy']:<10} {m['strategy']} {m['model']:<13} {m['upgraded_share_pct']:6.2f}% rho={m['spearman_rho']:.2f} "
                  f"[{m['rho_ci_low']:.2f},{m['rho_ci_high']:.2f}] top5 {m['top5_most_shaded'] or '-'} "
                  f"regret={m['regret_most_shaded_pct'] if m['regret_most_shaded_pct'] == '' else round(m['regret_most_shaded_pct'], 1)} "
                  f"dom {m['domain_pct_diff_vs_ref']:+.1f}% buried={m['n_buried']} EUR5.5cm={m['cost_eur_vexcel_5p5cm']:.2f}")
        return
    if a.v2:
        shade_root = ROOT / cfg['umep_output_dir'].split('{tag}')[0]
        mt, rl, svf = run_v2(cfg, shade_root, pts, str(ROOT / cfg['dsm_inputs']),
                             ROOT / 'data/processed/pre_svf/dtm_0p5m.tif', core, ROOT / 'tables',
                             ROOT / cfg['outputs']['figure_dir'], a.source, a.radius,
                             ROOT / 'data/verification/svf_points.csv', ROOT / 'data/processed/svf_sf')
        for m in mt:
            if m['sampling'] == 'point':
                print(f"{m['policy']:<11} {m['res_m']:>4g} m n={m['n_valid']:>2} rho={m['spearman_rho']:.2f} "
                      f"[{m['rho_ci_low']:.2f},{m['rho_ci_high']:.2f}] top5 {m['top5_most_shaded'] or '-'} "
                      f"moved={m['n_moved']} unreloc={m['n_unrelocatable']} disp med/max={m['disp_median_m']:.1f}/{m['disp_max_m']:.1f}")
        for m in svf:
            print(f"SVF {m['scenario']} {m['policy']:<11} {m['res_m']:>4g} m n={m['n_valid']:>2} rho={m['spearman_rho']:.3f} "
                  f"[{m['rho_ci_low']:.2f},{m['rho_ci_high']:.2f}] {m['ci_note']}")
        return
    shade_root = ROOT / cfg['umep_output_dir'].split('{tag}')[0]
    _, mt = run(cfg, shade_root, pts, str(ROOT / cfg['dsm_inputs']), core,
                ROOT / Path(cfg['outputs']['points_csv']).parent, ROOT / cfg['outputs']['figure_dir'], a.source)
    for m in mt:
        if m['sampling'] == 'point':
            print(f"{m['policy']:<11} {m['res_m']:>4g} m n={m['n_valid']:>2} rmse={m['rmse']:.3f} "
                  f"rho={m['spearman_rho']:.2f} top5 {m['top5_most_shaded'] or '-'} domain {m['domain_pct_diff_vs_ref']:+.1f}%")


if __name__ == '__main__':
    main()
