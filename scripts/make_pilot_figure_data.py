#!/usr/bin/env python3
"""Collect every value for pilot Figure 2 (panels a-d) into one tidy long CSV.

Reads only committed/derived tables (no rasters):
  a  tables/shade_metrics_v2.csv, tables/shade_dec_metrics.csv  (domain sunlit fraction change)
  b  tables/shade_metrics_v2.csv (June rho + CI), tables/shade_dec_points.csv (December rho; CI
     computed here with the same bootstrap as v2: 10k, seed 20260621), tables/svf_metrics_ci.csv (SVF S)
  c  tables/regret_existing.csv (top-5 overlap + regret, June/December)
  d  tables/hybrid_metrics.csv (targeted upgrade a/b/c; written by shade_extract_metrics.py --hybrid)
Writes tables/pilot_figure_data.csv with columns:
  panel, variable, season, policy, model, res_m, upgraded_share_pct, metric, value, ci_low, ci_high, n_valid, source
"""
import csv, sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts')); sys.path.insert(0, str(ROOT))
from shade_extract_metrics import boot_ci, spearman  # noqa: E402

T = ROOT / 'tables'
rd = lambda f: list(csv.DictReader(open(T / f)))
fl = lambda v: float(v) if v not in ('', None) else float('nan')
rows = []


def add(panel, variable, season, policy, res_m, metric, value, source, ci=(float('nan'),) * 2, n='', model='', share=''):
    rows.append(dict(panel=panel, variable=variable, season=season, policy=policy, model=model, res_m=res_m,
                     upgraded_share_pct=share, metric=metric, value=value, ci_low=ci[0], ci_high=ci[1],
                     n_valid=n, source=source))


jun = [m for m in rd('shade_metrics_v2.csv') if m['sampling'] == 'point']
dec = [m for m in rd('shade_dec_metrics.csv') if m['sampling'] == 'point']
# a: domain sunlit fraction (policy-independent; take all_points rows)
for season, ms, src in (('June', jun, 'shade_metrics_v2.csv'), ('December', dec, 'shade_dec_metrics.csv')):
    for m in ms:
        if m['policy'] == 'all_points':
            add('a', 'shade', season, 'domain', fl(m['res_m']), 'domain_mean_sunlit', fl(m['domain_mean_sunlit']), src)
            add('a', 'shade', season, 'domain', fl(m['res_m']), 'domain_pct_diff_vs_ref', fl(m['domain_pct_diff_vs_ref']), src)
# b: rho with CI
for m in jun:
    add('b', 'shade', 'June', m['policy'], fl(m['res_m']), 'spearman_rho', fl(m['spearman_rho']), 'shade_metrics_v2.csv',
        (fl(m['rho_ci_low']), fl(m['rho_ci_high'])), m['n_valid'])
pts = rd('shade_dec_points.csv')
for policy, col in (('all_points', 'sunlit_raw'), ('nan_buried', 'sunlit')):
    ref = {p['point_id']: fl(p[col]) for p in pts if fl(p['res_m']) == 0.5}
    for r in (0.5, 1.0, 5.0, 30.0):
        val = {p['point_id']: fl(p[col]) for p in pts if fl(p['res_m']) == r}
        ids = sorted(i for i in ref if ref[i] == ref[i] and val[i] == val[i])
        a, b = [ref[i] for i in ids], [val[i] for i in ids]
        rho = spearman(a, b) if len(ids) >= 3 else float('nan')
        ci = boot_ci(a, b)
        published = next(fl(m['spearman_rho']) for m in dec if m['policy'] == policy and fl(m['res_m']) == r)
        assert (rho != rho and published != published) or abs(rho - published) < 1e-12, (policy, r, rho, published)
        add('b', 'shade', 'December', policy, r, 'spearman_rho', rho, 'shade_dec_points.csv (CI computed here)',
            (ci['rho_ci_low'], ci['rho_ci_high']), len(ids))
for m in rd('svf_metrics_ci.csv'):
    if m['scenario'] == 'S':
        add('b', 'svf_S', 'n/a', m['policy'], fl(m['res_m']), 'spearman_rho', fl(m['spearman_rho']), 'svf_metrics_ci.csv',
            (fl(m['rho_ci_low']), fl(m['rho_ci_high'])), m['n_valid'])
# c: top-5 overlap and regret
for m in rd('regret_existing.csv'):
    t5 = m['top5_most_shaded']
    add('c', 'shade', m['season'], m['policy'], fl(m['res_m']), 'top5_most_shaded_overlap',
        fl(t5.split('/')[0]) if t5 else float('nan'), 'regret_existing.csv', n=m['n_valid'])
    for k in ('regret_most_shaded_pct', 'regret_least_shaded_pct'):
        add('c', 'shade', m['season'], m['policy'], fl(m['res_m']), k, fl(m[k]), 'regret_existing.csv', n=m['n_valid'])
# d: targeted upgrade
hp = T / 'hybrid_metrics.csv'
if hp.exists():
    for m in rd('hybrid_metrics.csv'):
        for k in ('spearman_rho', 'top5_most_shaded', 'regret_most_shaded_pct', 'regret_least_shaded_pct',
                  'domain_pct_diff_vs_ref', 'upgraded_area_km2', 'cost_eur_vexcel_5p5cm', 'cost_eur_vexcel_15cm',
                  'cost_usd_usgs_ql1', 'cost_usd_usgs_ql2'):
            v = m[k]; v = fl(v.split('/')[0]) if k == 'top5_most_shaded' and v else fl(v)
            ci = (fl(m['rho_ci_low']), fl(m['rho_ci_high'])) if k == 'spearman_rho' else (float('nan'),) * 2
            add('d', 'shade', 'June', m['policy'], 0.5 if m['model'] != '5m' else 5.0, k, v, 'hybrid_metrics.csv',
                ci, m['n_valid'], model=f"{m['strategy']}:{m['model']}", share=fl(m['upgraded_share_pct']))
with open(T / 'pilot_figure_data.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(f'wrote tables/pilot_figure_data.csv: {len(rows)} rows')
for r in rows:
    if r['panel'] == 'b' and r['season'] == 'December':
        print(f"Dec {r['policy']:<10} {r['res_m']:>4g} m rho={r['value']:.3f} CI [{r['ci_low']:.2f}, {r['ci_high']:.2f}] n={r['n_valid']}")
