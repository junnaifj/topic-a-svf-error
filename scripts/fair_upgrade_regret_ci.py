#!/usr/bin/env python3
"""Bootstrap CIs, paired comparisons and a spatial re-score for the fair targeted-upgrade test.

Reads existing outputs only (no shade runs, no writes outside tables/):
  data/processed/shade/{0p5m,5m,hybrid_00pct}/Shadow_*.tif, data/processed/shade/fair_upgrade/<tag>/{mask5.npy,
  sunlit_0900_1700_f64.npy}, tables/hybrid_fair_eval_points.csv, tables/hybrid_fair_runs.csv (consistency check).
Selection functions are imported from scripts/fair_upgrade_test.py (not modified, not run).

  .venv/bin/python scripts/fair_upgrade_regret_ci.py --selftest
  .venv/bin/python scripts/fair_upgrade_regret_ci.py --run      # tables/hybrid_fair_ci.csv, tables/hybrid_fair_spatial.csv

Set R200 (200 held-out outdoor cells), June 09:00-17:00. Policies: all_points (buried observers kept) and nan_buried.
(a) Percentile 95% CIs from B point-resamples (fixed seed), the same resample indices for every model (paired).
(b) Paired comparisons: share of resamples in which morph regret_k20 < comparator regret_k20 (comparators: each random
    seed, all-5 m on the 0.5 m grid, native 5 m) and the 95% CI of the difference (morph - comparator).
(c) Spatial re-score: all models re-scored on the R200 points whose own 5 m block is not upgraded by the morph mask
    of that share, and on points at least 10 m (2 blocks) from any morph-upgraded block.
Pass criterion (defined 30 Oct 2026, after the first results; not pre-registered), per share, policy all_points:
  P1 morph regret_k20 < all-5 m (0.5 m grid) and < native 5 m, with paired-bootstrap P(morph lower) >= 0.95 for both;
  P2 morph strictly better than >= 18 of 20 random seeds (point estimate) and median over seeds of P(morph lower) >= 0.90.
"""
from __future__ import annotations
import argparse, csv, sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts')); sys.path.insert(0, str(ROOT))
import fair_upgrade_test as fut  # noqa: E402  (import only; functions reused, nothing run)
import shade_extract_metrics as sem  # noqa: E402

N_BOOT = 2000
SEED = 20261030
K = 20
BUFFER_BLOCKS = 2  # 2 x 5 m = 10 m
TOL = 1e-9  # regrets equal to within float rounding count as ties, not wins


def avg_rank(x):
    """1-based average ranks for ties (same as sem.rank), vectorised."""
    _, inv, cnt = np.unique(x, return_inverse=True, return_counts=True)
    return (np.cumsum(cnt) - (cnt - 1) / 2)[inv].astype(float)


def rho(a, b):
    ra, rb = avg_rank(a), avg_rank(b); ra -= ra.mean(); rb -= rb.mean()
    d = np.sqrt((ra ** 2).sum() * (rb ** 2).sum())
    return float((ra * rb).sum() / d) if d else float('nan')


def regret(ref, val, k=K):
    """Most-shaded regret (%), as sem.regret_pct: benefit = 1 - ref sunlit; stable ties in input order."""
    best = np.argsort(ref, kind='stable')[:k]; chosen = np.argsort(val, kind='stable')[:k]
    b = 1 - ref; sb = b[best].sum()
    return float(100 * (sb - b[chosen].sum()) / sb) if sb else float('nan')


def score(ref, val, idx=None):
    if idx is not None:
        ref, val = ref[idx], val[idx]
    ok = np.isfinite(ref) & np.isfinite(val); ref, val = ref[ok], val[ok]
    if ok.sum() < max(K, 10):
        return float('nan'), float('nan'), int(ok.sum())
    return rho(ref, val), regret(ref, val), int(ok.sum())


def pct(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return (float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))) if x.size else (float('nan'),) * 2


def load_models():
    import rasterio
    z05, t05, z5, t5, dtm05, dtm5, prof, crs = fut.load_inputs()
    R = list(csv.DictReader(open(ROOT / 'tables/hybrid_fair_eval_points.csv')))
    shade = ROOT / 'data/processed/shade'

    def vals(grid, gtr, dsm, dtr):
        v = fut.point_values(grid, gtr, dsm, dtr, R)
        return (np.array([v[p['point_id']]['raw'] for p in R]), np.array([v[p['point_id']]['nb'] for p in R]))

    models = {}
    g, gt, *_ = sem.sunlit_grid(shade / '0p5m', fut.SCFG, 'steps'); models['ref_0p5m'] = ('ref', 1.0, '', vals(g, gt, z05, t05), None)
    g, gt, *_ = sem.sunlit_grid(shade / '5m', fut.SCFG, 'steps'); models['native_5m'] = ('baseline', 0.0, '', vals(g, gt, z5, t5), None)
    g, gt, *_ = sem.sunlit_grid(shade / 'hybrid_00pct', fut.SCFG, 'steps')
    d, dtr = sem.read_valid(shade / 'hybrid_00pct/dsm_hybrid_00pct.tif'); models['hybrid_00pct'] = ('baseline', 0.0, '', vals(g, gt, d, dtr), None)
    for tag, (rule, s, seed) in fut.plan().items():
        m5 = np.load(fut.OUT / tag / 'mask5.npy')
        m_chk = fut.mask_for(rule, s, seed, z5, dtm5)
        assert np.array_equal(m5, m_chk), f'mask not reproducible: {tag}'
        g = np.load(fut.OUT / tag / 'sunlit_0900_1700_f64.npy')
        models[tag] = (rule, s, seed if seed is not None else '', vals(g, t05, fut.hybrid(z05, z5, m5), t05), m5)
    rc = [rasterio.transform.rowcol(t5, float(p['x']), float(p['y'])) for p in R]
    return models, np.array(rc), R


def check_against_runs(models):
    runs = [r for r in csv.DictReader(open(ROOT / 'tables/hybrid_fair_runs.csv')) if r['eval_set'] == 'R200']
    ref = models['ref_0p5m'][3]; n = 0
    for r in runs:
        if r['model'] not in models or r['model'] == 'ref_0p5m':
            continue
        pi = 0 if r['policy'] == 'all_points' else 1
        rh, rg, _ = score(ref[pi], models[r['model']][3][pi])
        assert abs(rh - float(r['spearman_rho'])) < 1e-9 and abs(rg - float(r['regret_k20_most_shaded_pct'])) < 1e-9, (r['model'], r['policy'], rh, rg)
        n += 1
    return n


def run():
    models, rc, R = load_models()
    n_chk = check_against_runs(models)
    print(f'reproduced {n_chk} R200 rows of hybrid_fair_runs.csv exactly', flush=True)
    n = len(R); idx = np.random.default_rng(SEED).integers(0, n, (N_BOOT, n))
    ref = models['ref_0p5m'][3]
    boot = {}  # (tag, policy) -> (rho array, regret array)
    for tag, (rule, s, seed, v, _) in models.items():
        if tag == 'ref_0p5m':
            continue
        for pi, pol in enumerate(('all_points', 'nan_buried')):
            out = np.array([score(ref[pi], v[pi], j)[:2] for j in idx])
            boot[tag, pol] = (out[:, 0], out[:, 1])
        print(tag, flush=True)
    rows = []
    shares = fut.CFG['target_shares']
    for pi, pol in enumerate(('all_points', 'nan_buried')):
        for tag, (rule, s, seed, v, _) in models.items():
            if tag == 'ref_0p5m':
                continue
            rh, rg, nv = score(ref[pi], v[pi]); br, bg = boot[tag, pol]
            rows.append(dict(kind='model', model=tag, rule=rule, share_pct=100 * s, seed=seed, policy=pol, n_valid=nv,
                             rho=rh, rho_lo=pct(br)[0], rho_hi=pct(br)[1], regret_k20=rg, regret_lo=pct(bg)[0], regret_hi=pct(bg)[1]))
        for s in shares:
            p = f'{round(100 * s):02d}pct'; mor = f'morph_{p}'; rnd = [t for t in models if t.startswith(f'random_{p}_')]
            # pooled seed distribution of random selection (seed x point resampling)
            pr = np.concatenate([boot[t, pol][0] for t in rnd]); pg = np.concatenate([boot[t, pol][1] for t in rnd])
            pts = [score(ref[pi], models[t][3][pi]) for t in rnd]
            rows.append(dict(kind='random_pooled', model=f'random_{p}', rule='random', share_pct=100 * s, policy=pol,
                             n_valid=int(np.mean([x[2] for x in pts])), rho=float(np.mean([x[0] for x in pts])),
                             rho_lo=pct(pr)[0], rho_hi=pct(pr)[1], regret_k20=float(np.mean([x[1] for x in pts])),
                             regret_lo=pct(pg)[0], regret_hi=pct(pg)[1]))
            mg = boot[mor, pol][1]; m_pt = score(ref[pi], models[mor][3][pi])[1]
            for comp in ['hybrid_00pct', 'native_5m'] + rnd:
                cg = boot[comp, pol][1]; ok = np.isfinite(mg) & np.isfinite(cg); dlt = np.where(np.abs(mg[ok] - cg[ok]) < TOL, 0.0, mg[ok] - cg[ok])
                c_pt = score(ref[pi], models[comp][3][pi])[1]
                rows.append(dict(kind='paired', model=mor, comparator=comp, share_pct=100 * s, policy=pol,
                                 regret_k20=m_pt, comparator_regret_k20=c_pt, diff=0.0 if abs(m_pt - c_pt) < TOL else m_pt - c_pt,
                                 diff_lo=pct(dlt)[0], diff_hi=pct(dlt)[1], p_morph_lower=float(np.mean(dlt < 0)),
                                 p_morph_lower_or_equal=float(np.mean(dlt <= 0)), n_boot=int(ok.sum())))
            prs = [r for r in rows if r['kind'] == 'paired' and r['model'] == mor and r['policy'] == pol]
            base = {r['comparator']: r for r in prs if not r['comparator'].startswith('random')}
            rr = [r for r in prs if r['comparator'].startswith('random')]
            n_beat = sum(r['diff'] < 0 for r in rr); med_p = float(np.median([r['p_morph_lower'] for r in rr]))
            p1 = all(base[b]['diff'] < 0 and base[b]['p_morph_lower'] >= 0.95 for b in ('hybrid_00pct', 'native_5m'))
            p2 = n_beat >= 18 and med_p >= 0.90
            rows.append(dict(kind='criterion', model=mor, share_pct=100 * s, policy=pol,
                             p_vs_all5m_grid=base['hybrid_00pct']['p_morph_lower'], p_vs_native5m=base['native_5m']['p_morph_lower'],
                             seeds_beaten=n_beat, median_p_vs_random=med_p, P1=p1, P2=p2, PASS=p1 and p2))
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    sem.write_csv(ROOT / 'tables/hybrid_fair_ci.csv', [{k: r.get(k, '') for k in keys} for r in rows])
    # (c) spatial re-score
    srows = []
    for s in shares:
        p = f'{round(100 * s):02d}pct'; m5 = models[f'morph_{p}'][4]
        inside = m5[rc[:, 0], rc[:, 1]]
        near = np.zeros(len(rc), bool)
        for i, (r, c) in enumerate(rc):
            near[i] = m5[max(r - BUFFER_BLOCKS, 0):r + BUFFER_BLOCKS + 1, max(c - BUFFER_BLOCKS, 0):c + BUFFER_BLOCKS + 1].any()
        for subset, sel in (('outside_upgraded_block', ~inside), ('ge10m_from_upgraded_block', ~near)):
            sidx = np.flatnonzero(sel)
            for pi, pol in enumerate(('all_points', 'nan_buried')):
                res = {}
                for tag in ['native_5m', 'hybrid_00pct', f'morph_{p}'] + [t for t in models if t.startswith(f'random_{p}_')]:
                    res[tag] = score(ref[pi], models[tag][3][pi], sidx)
                rnd = [v for t, v in res.items() if t.startswith('random')]
                for tag in ['native_5m', 'hybrid_00pct', f'morph_{p}']:
                    srows.append(dict(share_pct=100 * s, subset=subset, n_points=len(sidx), policy=pol, model=tag,
                                      n_valid=res[tag][2], rho=res[tag][0], regret_k20=res[tag][1]))
                mg = res[f'morph_{p}'][1]
                srows.append(dict(share_pct=100 * s, subset=subset, n_points=len(sidx), policy=pol, model=f'random_{p}_mean',
                                  n_valid=int(np.mean([x[2] for x in rnd])), rho=float(np.nanmean([x[0] for x in rnd])),
                                  regret_k20=float(np.nanmean([x[1] for x in rnd])),
                                  seeds_morph_strictly_better=int(sum(x[1] > mg + TOL for x in rnd if np.isfinite(x[1])))))
    sk = []
    for r in srows:
        sk += [k for k in r if k not in sk]
    sem.write_csv(ROOT / 'tables/hybrid_fair_spatial.csv', [{k: r.get(k, '') for k in sk} for r in srows])
    for r in rows:
        if r['kind'] == 'criterion':
            print(r)
    print('wrote tables/hybrid_fair_ci.csv, tables/hybrid_fair_spatial.csv')


def selftest():
    rng = np.random.default_rng(1)
    for _ in range(200):
        a = np.round(rng.random(30), 2); b = np.round(a + rng.normal(0, .2, 30), 2)
        ids = [f'P{i:03d}' for i in range(30)]; ra = dict(zip(ids, a)); rb = dict(zip(ids, b))
        assert abs(rho(a, b) - sem.spearman(list(a), list(b))) < 1e-12
        assert abs(regret(a, b, 5) - sem.regret_pct(ids, ra, rb, 5, 'most_shaded')) < 1e-9
    x = np.linspace(0, 1, 40)
    assert score(x, x)[1] == 0 and abs(score(x, x)[0] - 1) < 1e-12
    y = x.copy(); y[:5] = np.nan; assert score(x, y)[2] == 35
    assert pct([1, 2, 3, np.nan])[0] >= 1
    print('SELFTEST fair_upgrade_regret_ci PASS')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--selftest', action='store_true'); ap.add_argument('--run', action='store_true')
    a = ap.parse_args()
    if a.selftest: selftest()
    if a.run: run()
