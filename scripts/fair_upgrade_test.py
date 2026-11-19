#!/usr/bin/env python3
"""Fair targeted-upgrade test (June shade): morphology-based block selection vs random blocks.

Selection uses ONLY the 5 m DSM and the 5 m (block-mean) DTM (config/hybrid_fair_config.json):
no checkpoint locations, no 0.5 m data, no shade output. Evaluation on held-out points:
the 15 B checkpoints and 200 random outdoor 0.5 m cells (fixed seed).

  .venv/bin/python scripts/fair_upgrade_test.py --selftest   # synthetic checks
  .venv/bin/python scripts/fair_upgrade_test.py --validate   # in-memory wrapper == saved proximity hybrid_05pct steps
  .venv/bin/python scripts/fair_upgrade_test.py --run [--workers 5]   # shade runs (skips finished tags)
  .venv/bin/python scripts/fair_upgrade_test.py --score      # tables/hybrid_fair_*.csv
"""
from __future__ import annotations
import argparse, csv, datetime as dt, json, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import rasterio
from rasterio.warp import transform as warp_transform

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts')); sys.path.insert(0, str(ROOT))
import shade_extract_metrics as sem  # noqa: E402
from make_hybrid_dsm import upsample, K  # noqa: E402

CFG = json.loads((ROOT / 'config/hybrid_fair_config.json').read_text())
SCFG = json.loads((ROOT / 'config/shade_run_config.json').read_text())
HCFG = json.loads((ROOT / 'config/hybrid_upgrade_config.json').read_text())
CORE = json.loads((ROOT / 'config/domain_spec.json').read_text())['core_bounds']
OUT = ROOT / 'data/processed/shade/fair_upgrade'


# ---------------- selection (coarse data only) ----------------
def morph_score(ndsm5, win=5, open_thr=3.0):
    """H/W proxy per 5 m block. H = (P90 of window nDSM - block nDSM)+, W = max(n_open * 25/25 m... see config)."""
    nr, nc = ndsm5.shape; h = win // 2
    H = np.zeros_like(ndsm5); W = np.zeros_like(ndsm5)
    for r in range(nr):
        for c in range(nc):
            w = ndsm5[max(r - h, 0):r + h + 1, max(c - h, 0):c + h + 1]
            w = w[np.isfinite(w)]
            H[r, c] = max(np.percentile(w, 90) - ndsm5[r, c], 0.0) if w.size and np.isfinite(ndsm5[r, c]) else 0.0
            n_open = int(np.sum(w <= open_thr))
            W[r, c] = max(25.0 * n_open / 25.0, 5.0)
    return H / W, H, W


def select_morph(score, n_up):
    order = np.argsort(-score.ravel(), kind='stable')
    m = np.zeros(score.shape, bool); m.ravel()[order[:n_up]] = True
    return m


def select_random(shape, n_up, seed):
    m = np.zeros(shape, bool)
    m.ravel()[np.random.default_rng(seed).choice(m.size, n_up, replace=False)] = True
    return m


def hybrid(z05, z5, mask5):
    m05 = upsample(mask5.astype(np.uint8)).astype(bool)
    return np.where(m05, z05, upsample(z5))


# ---------------- headless shade, in memory ----------------
def window_sunlit(ds_ns, dsm, transform, crs, date=SCFG['date']):
    """Line-for-line umep_shadow_headless.run(), but step rasters are captured in memory (float32)."""
    dsm = dsm.astype(float).copy()
    if dsm.min() < 0:
        dsm = dsm + np.abs(dsm.min())
    h, w = dsm.shape
    minx = transform.c; miny = transform.f + w * transform.d + h * transform.e
    lons, lats = warp_transform(crs, 'EPSG:4326', [minx], [miny])
    t0, t1 = (int(t.replace(':', '')) for t in SCFG['window_local']); day = date.replace('-', '')
    steps = {}

    def saveraster(_g, filename, raster):
        m = sem.STEP_RE.match(Path(filename).name)
        if m and m.group(1) == day and t0 <= int(m.group(2)) <= t1:
            steps[m.group(2)] = np.asarray(raster, dtype='float32')
    ds_ns['saveraster'] = saveraster
    d = dt.datetime.strptime(date, '%Y-%m-%d')
    ds_ns['dailyshading'](dsm, 0, 0, 1 / transform.a, lons[0], lats[0], h, w, [d.year, d.month, d.day, 0, 0, 0],
                          SCFG['utc_offset_h'], 0, float(SCFG['umep_time_interval_min']), 0, _FB(), '/nonexistent', None,
                          0.0, 0, 0, 0, 0)
    assert len(steps) == SCFG['expected_steps_in_window'], len(steps)
    stack = np.stack([steps[k].astype('float64') for k in sorted(steps)])
    return np.mean(stack, axis=0), len(steps)


class _FB:
    def isCanceled(self): return False
    def setProgress(self, *_): pass
    def setProgressText(self, *_): pass


def load_inputs():
    from src.p5_block_mean import block_mean
    z05, t05 = sem.read_valid(ROOT / CFG['reference_dsm'])
    z5, t5 = sem.read_valid(ROOT / CFG['base_dsm'])
    dtm05, _ = sem.read_valid(ROOT / CFG['dtm_0p5m'])
    dtm5 = block_mean(dtm05, t05, 5)['z']
    with rasterio.open(ROOT / CFG['reference_dsm']) as s:
        prof, crs = s.profile, s.crs
    return z05, t05, z5, t5, dtm05, dtm5, prof, crs


def plan():
    """All runs: tag -> (rule, share, seed). Masks are rebuilt deterministically in workers."""
    runs = {}
    for s in CFG['target_shares']:
        p = f'{round(100 * s):02d}pct'
        runs[f'morph_{p}'] = ('morph', s, None)
        for i in range(CFG['random_baseline']['n_seeds']):
            runs[f'random_{p}_s{i:02d}'] = ('random', s, CFG['random_baseline']['seed_base'] + i)
    return runs


def mask_for(rule, share, seed, z5, dtm5, _cache={}):
    n_up = int(round(share * z5.size))
    if rule == 'morph':
        if 'S' not in _cache:
            _cache['S'] = morph_score(z5 - dtm5, CFG['morphology_rule']['window_blocks'], CFG['morphology_rule']['open_threshold_m'])
        return select_morph(_cache['S'][0], n_up)
    return select_random(z5.shape, n_up, seed)


_W = {}


def _init():
    import umep_shadow_headless as u
    _W['ns'], _W['meta'] = u.load_umep()
    _W['inp'] = load_inputs()


def _work(item):
    tag, (rule, share, seed) = item
    z05, t05, z5, t5, dtm05, dtm5, prof, crs = _W['inp']
    m5 = mask_for(rule, share, seed, z5, dtm5)
    hyb = hybrid(z05, z5, m5)
    t = time.time(); grid, n = window_sunlit(_W['ns'], hyb, t05, crs)
    od = OUT / tag; od.mkdir(parents=True, exist_ok=True)
    p = dict(prof); p.update(dtype='float32', nodata=-9999.0, compress='LZW', count=1)
    with rasterio.open(od / 'sunlit_0900_1700.tif', 'w', **p) as dst:
        dst.write(grid.astype('float32'), 1)
    np.save(od / 'mask5.npy', m5)
    np.save(od / 'sunlit_0900_1700_f64.npy', grid)
    meta = dict(tag=tag, rule=rule, share=share, seed=seed, n_blocks=int(m5.sum()), n_steps=n,
                seconds=round(time.time() - t, 1), umep=_W['meta'], date=SCFG['date'])
    (od / 'run_meta.json').write_text(json.dumps(meta, indent=1) + '\n')
    return tag, meta['seconds']


def do_run(workers):
    import multiprocessing as mp
    todo = [(t, v) for t, v in plan().items() if not (OUT / t / 'run_meta.json').exists()]
    print(f'{len(todo)} runs to do', flush=True)
    with mp.get_context('spawn').Pool(workers, initializer=_init) as pool:
        for tag, s in pool.imap_unordered(_work, todo):
            print(f'{dt.datetime.now():%H:%M:%S} {tag} {s}s', flush=True)


def do_validate():
    _init(); z05, t05, z5, t5, dtm05, dtm5, prof, crs = _W['inp']
    hz, _ = sem.read_valid(ROOT / 'data/processed/shade/hybrid_05pct/dsm_hybrid_05pct.tif')
    g, n = window_sunlit(_W['ns'], hz, t05, crs)
    ref, *_ = sem.sunlit_grid(ROOT / 'data/processed/shade/hybrid_05pct', SCFG, 'steps')
    nd = int(np.sum(g != ref)); print(json.dumps(dict(n_steps=n, n_diff_cells=nd, identical=nd == 0)))
    sys.exit(0 if nd == 0 else 1)


# ---------------- evaluation ----------------
def eval_points(dsm05, dtm05, t05):
    rc = CFG['eval_points']['R']; w, s, e, n = CORE
    c0, r0 = ~t05 * (w, n); c1, r1 = ~t05 * (e, s)
    r0, r1, c0, c1 = int(np.floor(r0)), int(np.ceil(r1)), int(np.floor(c0)), int(np.ceil(c1))
    rr, cc = np.mgrid[r0:r1, c0:c1]
    ok = (dsm05[r0:r1, c0:c1] - dtm05[r0:r1, c0:c1]) <= sem.OBS_H
    cand = np.flatnonzero(ok.ravel())
    pick = np.sort(np.random.default_rng(rc['seed']).choice(cand, rc['n'], replace=False))
    out = []
    for j, i in enumerate(pick):
        r, c = int(rr.ravel()[i]), int(cc.ravel()[i]); x, y = t05 * (c + 0.5, r + 0.5)
        out.append(dict(point_id=f'R{j:03d}', x=x, y=y, row=r, col=c, dtm05=dtm05[r, c], z_obs=dtm05[r, c] + sem.OBS_H))
    return out


def point_values(grid, gtr, dsm, dtr, pts):
    v = {}
    for p in pts:
        x, y = float(p['x']), float(p['y']); r, c = rasterio.transform.rowcol(dtr, x, y)
        bur = bool(dsm[r, c] > float(p['z_obs'])); raw = sem.sample(grid, gtr, x, y)
        v[p['point_id']] = dict(raw=raw, nb=float('nan') if bur else raw, buried=bur)
    return v


def topk(ids, ref, val, k, low):
    return sem.topk_overlap(ids, ref, val, k, low)


def metrics(ref, val, k_list, boot):
    ids = [i for i in ref if np.isfinite(ref[i]) and np.isfinite(val[i])]
    a = [ref[i] for i in ids]; b = [val[i] for i in ids]
    out = dict(n_valid=len(ids), spearman_rho=sem.spearman(a, b) if len(ids) >= 3 else float('nan'))
    if boot:
        out.update({k: v for k, v in sem.boot_ci(a, b).items() if k in ('rho_ci_low', 'rho_ci_high', 'ci_note')})
    ok = len(ids) >= SCFG['top_k_min_valid']
    for k in k_list:
        out[f'top{k}_most_shaded'] = topk(ids, ref, val, k, True) if ok else ''
        out[f'top{k}_least_shaded'] = topk(ids, ref, val, k, False) if ok else ''
        out[f'regret_k{k}_most_shaded_pct'] = sem.regret_pct(ids, ref, val, k, 'most_shaded') if ok else ''
        out[f'regret_k{k}_least_shaded_pct'] = sem.regret_pct(ids, ref, val, k, 'least_shaded') if ok else ''
    return out


def do_score():
    z05, t05, z5, t5, dtm05, dtm5, prof, crs = load_inputs()
    B = [p for p in csv.DictReader(open(ROOT / SCFG['points'])) if p['point_id'].startswith('B_')]
    assert len(B) == 15
    R = eval_points(z05, dtm05, t05)
    sem.write_csv(ROOT / 'tables/hybrid_fair_eval_points.csv', R)
    pr = HCFG['prices_illustrative']; area_dom = z5.size * 25 / 1e6
    shade = ROOT / 'data/processed/shade'
    models = []  # (model, rule, share, seed, grid, gtr, dsm, dtr, boot)
    g, gt, *_ = sem.sunlit_grid(shade / '0p5m', SCFG, 'steps'); models.append(('ref_0p5m', 'all_0p5m', 1.0, '', g, gt, z05, t05, True))
    g, gt, *_ = sem.sunlit_grid(shade / '5m', SCFG, 'steps'); models.append(('native_5m', 'all_5m_native', 0.0, '', g, gt, z5, t5, True))
    for tag in HCFG['tags'].values():
        g, gt, *_ = sem.sunlit_grid(shade / tag, SCFG, 'steps')
        d, dtr = sem.read_valid(shade / tag / f'dsm_{tag}.tif'); s = float(tag[7:9]) / 100
        models.append((tag if s == 0 else tag.replace('hybrid', 'proximity'), 'all_5m_on_0p5m_grid' if s == 0 else 'proximity_CIRCULAR', s, '', g, gt, d, dtr, True))
    for tag, (rule, s, seed) in plan().items():
        f = OUT / tag / 'sunlit_0900_1700_f64.npy'
        if not f.exists():
            print('missing', tag); continue
        m5 = np.load(OUT / tag / 'mask5.npy')
        models.append((tag, rule, s, seed if seed is not None else '', np.load(f), t05, hybrid(z05, z5, m5), t05, rule == 'morph'))
    rows = []; dom_ref = None
    for name, rule, s, seed, g, gt, d, dtr, boot in models:
        dom = sem.core_mean(g, gt, None, CORE); dom_ref = dom if name == 'ref_0p5m' else dom_ref
        area = s * area_dom; mi2 = area / pr['km2_per_mi2']
        for set_name, pts, ks in (('B15', B, [5]), ('R200', R, [5, 20])):
            vref = point_values(models[0][4], models[0][5], models[0][6], models[0][7], pts)
            v = point_values(g, gt, d, dtr, pts)
            for policy, key in (('all_points', 'raw'), ('nan_buried', 'nb')):
                ref = {i: x[key] for i, x in vref.items()}; val = {i: x[key] for i, x in v.items()}
                rows.append(dict(model=name, rule=rule, upgraded_share_pct=100 * s, seed=seed, eval_set=set_name, policy=policy,
                                 n_buried=sum(x['buried'] for x in v.values()), **metrics(ref, val, ks, boot),
                                 domain_mean_sunlit=dom, domain_pct_diff_vs_ref=100 * (dom - dom_ref) / dom_ref,
                                 upgraded_area_km2=area, cost_eur_vexcel_up42_5p5cm=area * pr['vexcel_up42_5p5cm_eur_per_km2'],
                                 cost_usd_usgs_ql1=mi2 * pr['usgs_neea_ql1_usd_per_mi2_fy2011'], price_note='illustrative'))
        print(name, flush=True)
    keys = sorted({k for r in rows for k in r}, key=lambda k: [k for r in rows for k in r].index(k))
    rows = [{k: r.get(k, '') for k in keys} for r in rows]
    sem.write_csv(ROOT / 'tables/hybrid_fair_runs.csv', rows)
    # summary: single models as-is; random runs -> mean/min/max per share x set x policy
    num = [k for k in keys if k.startswith(('spearman', 'top', 'regret', 'domain', 'n_buried'))]
    summ = [dict(r, stat='value', n_seeds='') for r in rows if r['rule'] != 'random']
    for s in CFG['target_shares']:
        for set_name in ('B15', 'R200'):
            for policy in ('all_points', 'nan_buried'):
                grp = [r for r in rows if r['rule'] == 'random' and abs(r['upgraded_share_pct'] - 100 * s) < 1e-9
                       and r['eval_set'] == set_name and r['policy'] == policy]
                if not grp:
                    continue
                for stat, fn in (('mean', np.nanmean), ('min', np.nanmin), ('max', np.nanmax)):
                    d = {k: '' for k in keys}; d.update(model=f'random_{round(100*s):02d}pct', rule='random', upgraded_share_pct=100 * s,
                                                        eval_set=set_name, policy=policy, upgraded_area_km2=grp[0]['upgraded_area_km2'],
                                                        cost_eur_vexcel_up42_5p5cm=grp[0]['cost_eur_vexcel_up42_5p5cm'],
                                                        cost_usd_usgs_ql1=grp[0]['cost_usd_usgs_ql1'], price_note='illustrative')
                    for k in num:
                        xs = [float(r[k]) for r in grp if r[k] != '']
                        d[k] = float(fn(xs)) if xs else ''
                    d.update(stat=stat, n_seeds=len(grp)); summ.append(d)
                # how many random seeds the morphology rule beats (strictly; lower is better for regret/domain bias)
                mor = [r for r in rows if r['rule'] == 'morph' and abs(r['upgraded_share_pct'] - 100 * s) < 1e-9
                       and r['eval_set'] == set_name and r['policy'] == policy]
                if mor:
                    d = {k: '' for k in keys}; d.update(model=f'morph_vs_random_{round(100*s):02d}pct', rule='comparison',
                                                        upgraded_share_pct=100 * s, eval_set=set_name, policy=policy)
                    for k in num:
                        if mor[0][k] == '' or k == 'n_buried':
                            continue
                        lower = k.startswith(('regret', 'domain'))
                        xs = [float(r[k]) for r in grp if r[k] != '']; mv = float(mor[0][k])
                        d[k] = sum((x > mv) if lower else (x < mv) for x in xs)
                    d.update(stat='n_seeds_morph_strictly_better', n_seeds=len(grp)); summ.append(d)
    sem.write_csv(ROOT / 'tables/hybrid_fair_metrics.csv', [{k: r.get(k, '') for k in ['stat', 'n_seeds'] + keys} for r in summ])
    print('wrote tables/hybrid_fair_metrics.csv, hybrid_fair_runs.csv, hybrid_fair_eval_points.csv')


def selftest():
    # canyon: two tall rows with a 1-block street between -> street blocks score highest
    nd = np.zeros((11, 11)); nd[:, 3] = 30; nd[:, 5] = 30; nd[:, 0:3] = 30
    S, H, W = morph_score(nd)
    assert S[5, 4] > S[5, 8] and H[5, 4] == 30 and S[5, 3] == 0, 'street in canyon outranks open area; roofs score 0'
    m = select_morph(S, 11); assert m[:, 4].all(), 'canyon column selected first'
    r1 = select_random((10, 10), 7, 1); r2 = select_random((10, 10), 7, 1)
    assert r1.sum() == 7 and np.array_equal(r1, r2), 'random selection reproducible'
    import inspect
    for f in (morph_score, select_morph, select_random):
        assert not ({'pts', 'points', 'x', 'y'} & set(inspect.signature(f).parameters)), 'selection must not see points'
    z5 = np.arange(4.).reshape(2, 2); z05 = upsample(z5) + 100; mk = np.array([[1, 0], [0, 0]], bool)
    h = hybrid(z05, z5, mk); assert (h[:K, :K] == z05[:K, :K]).all() and (h[K:, :] == upsample(z5)[K:, :]).all()
    ref = {f'P{i}': i / 10 for i in range(12)}
    mt = metrics(ref, dict(ref), [5], False); assert mt['spearman_rho'] == 1 and mt['regret_k5_most_shaded_pct'] == 0 and mt['top5_most_shaded'] == 5
    print('SELFTEST fair_upgrade_test PASS')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--selftest', action='store_true'); ap.add_argument('--validate', action='store_true')
    ap.add_argument('--run', action='store_true'); ap.add_argument('--score', action='store_true')
    ap.add_argument('--workers', type=int, default=5)
    a = ap.parse_args()
    if a.selftest: selftest()
    if a.validate: do_validate()
    if a.run: do_run(a.workers)
    if a.score: do_score()
