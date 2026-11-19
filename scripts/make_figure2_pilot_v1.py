#!/usr/bin/env python3
"""Figure 2 (pilot), Draft v1, 29 Oct 2026.
Built on a separate Linux workstation from read-only copies of repo tables (tables/*.csv; file sha256 values are listed in figures/figure2/README.md).
Repo copy added 30 Oct 2026 (see figures/figure2/README.md). The only change from the original box
script (sha256 recorded in the README) is the input/output paths: tables/ -> figures/figure2/.
Style follows scripts/make_pilot_figure_v4.py (DejaVu Sans, 8-10 pt, 16 cm width, 300 dpi).
Panels: (a) domain sunlit change + grid marker; (b) Spearman rho with 95% bootstrap CI,
all points vs relocated; (c) top-5 overlap + regret; (d) fair targeted-upgrade test.
"""
from pathlib import Path
import pandas as pd, numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import NullLocator, NullFormatter

ROOT = Path(__file__).resolve().parents[1]
D, OUT = ROOT / 'tables', ROOT / 'figures' / 'figure2'
OUT.mkdir(parents=True, exist_ok=True)
STYLE = {'font.family': 'DejaVu Sans', 'font.size': 8, 'axes.labelsize': 9, 'axes.titlesize': 10,
         'axes.titleweight': 'bold', 'xtick.labelsize': 8, 'ytick.labelsize': 8, 'legend.fontsize': 8,
         'pdf.fonttype': 42, 'svg.fonttype': 'none', 'axes.linewidth': .65,
         'savefig.facecolor': 'white', 'figure.facecolor': 'white'}
plt.rcParams.update(STYLE)
JUN, DEC, SVF, SHD, DARK, GREY = '#C77D9B', '#7E9CC6', '#9C8DC1', '#C77D9B', '#333333', '#888888'
RES = [0.5, 1, 5, 30]
rows = []  # tidy data table


def rec(panel, series, x, value, lo=np.nan, hi=np.nan, n=np.nan, src=''):
    rows.append(dict(panel=panel, series=series, x=x, value=value, ci_low=lo, ci_high=hi, n=n, source=src))


def logx(ax, vals):
    ax.set_xscale('log'); ax.set_xticks(vals, labels=[f'{v:g}' for v in vals])
    ax.xaxis.set_minor_locator(NullLocator()); ax.xaxis.set_minor_formatter(NullFormatter())
    ax.set_xlim(vals[0] * .8, vals[-1] * 1.3); ax.set_xlabel('Resolution (m)', labelpad=3)


def clean(ax):
    ax.tick_params(labelsize=8, pad=2, length=3)
    ax.spines[['top', 'right']].set_visible(False); ax.grid(axis='y', alpha=.18, lw=.5)


def band(ax):
    ax.axvspan(1, 5, color='#BDBDBD', alpha=.30, lw=0, zorder=0)


shv2 = pd.read_csv(D / 'shade_metrics_v2.csv'); dec = pd.read_csv(D / 'shade_dec_metrics.csv')
svf = pd.read_csv(D / 'svf_metrics_ci.csv'); reg = pd.read_csv(D / 'regret_existing.csv')
hyb = pd.read_csv(D / 'hybrid_metrics.csv'); fair = pd.read_csv(D / 'hybrid_fair_metrics.csv')
pt = lambda df, pol: df[(df.policy == pol) & (df.sampling == 'point')].set_index('res_m')

fig = plt.figure(figsize=(16 / 2.54, 14 / 2.54), dpi=300)
gs = fig.add_gridspec(2, 2, left=.085, right=.915, top=.95, bottom=.17, hspace=.55, wspace=.42)
axa, axb, axc = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, 0])
gsd = gs[1, 1].subgridspec(2, 1, hspace=.35); axd1, axd2 = fig.add_subplot(gsd[0]), fig.add_subplot(gsd[1])

# (a) domain sunlit change
for df, lab, col, src in [(pt(shv2, 'all_points'), 'June', JUN, 'shade_metrics_v2.csv'),
                          (pt(dec, 'all_points'), 'December', DEC, 'shade_dec_metrics.csv')]:
    y = [df.loc[r, 'domain_pct_diff_vs_ref'] for r in RES]
    axa.plot(RES, y, '-', color=col, lw=2, marker='o', ms=3.5, label=lab)
    for r, v in zip(RES, y): rec('a', f'domain_sunlit_pct_{lab}', r, v, src=src)
    for r, v in zip(RES[1:], y[1:]):
        axa.annotate(f'+{v:.0f}%', (r, v), xytext=(3, -11) if lab == 'June' else (-24, 5), textcoords='offset points', fontsize=7.5, color=col)
g = hyb[(hyb.policy == 'all_points') & (hyb.model == 'hybrid_00pct')].iloc[0]
axa.plot([5], [g.domain_pct_diff_vs_ref], 'o', mfc='white', mec=JUN, mew=1.2, ms=5, zorder=5)
axa.annotate('5 m on 0.5 m\ngrid: +10%', (5, g.domain_pct_diff_vs_ref), xytext=(5, -16), textcoords='offset points', fontsize=7, color='#555555')
rec('a', 'domain_sunlit_pct_June_5m_on_0p5m_grid', 5, g.domain_pct_diff_vs_ref, src='hybrid_metrics.csv (hybrid_00pct)')
axa.set_yscale('symlog', linthresh=10, linscale=.8); axa.set_yticks([0, 10, 50, 100, 250], labels=['0', '10', '50', '100', '250'])
axa.yaxis.set_minor_locator(NullLocator()); axa.set_ylim(-2, 420)
logx(axa, RES); band(axa); clean(axa); axa.axhline(0, color=GREY, lw=.6)
axa.set_ylabel('Domain sunlit change vs 0.5 m (%)', labelpad=3)
axa.set_title('(a) Shade lost to coarsening', loc='left', pad=5)
axa.legend(frameon=False, loc='upper left', handlelength=1.6)

# (b) Spearman rho with CI
R3 = [1, 5, 30]
for df, lab, col, off, src in [(svf[(svf.scenario == 'S')].pipe(lambda d: d[d.policy == 'all_points']).set_index('res_m'), 'SVF (S)', SVF, .94, 'svf_metrics_ci.csv'),
                               (pt(shv2, 'all_points'), 'Shade (June)', SHD, 1.06, 'shade_metrics_v2.csv')]:
    x = [r * off for r in R3]; y = [df.loc[r, 'spearman_rho'] for r in R3]
    lo = [df.loc[r, 'rho_ci_low'] for r in R3]; hi = [df.loc[r, 'rho_ci_high'] for r in R3]
    axb.errorbar(x, y, yerr=[np.subtract(y, lo), np.subtract(hi, y)], fmt='-o', color=col, lw=2, ms=3.5, elinewidth=.8, capsize=2, label=f'{lab}: all points')
    for r, v, a, b in zip(R3, y, lo, hi): rec('b', f'rho_{lab}_all_points', r, v, a, b, 15, src)
for df, lab, col, off, src in [(svf[(svf.scenario == 'S') & (svf.policy == 'relocated')].set_index('res_m'), 'SVF (S)', SVF, .94, 'svf_metrics_ci.csv'),
                               (pt(shv2, 'relocated'), 'Shade (June)', SHD, 1.06, 'shade_metrics_v2.csv')]:
    r = 5; v, a, b = df.loc[r, 'spearman_rho'], df.loc[r, 'rho_ci_low'], df.loc[r, 'rho_ci_high']
    axb.errorbar([r * off * 1.12], [v], yerr=[[v - a], [b - v]], fmt='o', mfc='white', mec=col, mew=1.2, color=col, elinewidth=.8, capsize=2, ls='none', ms=4.5)
    rec('b', f'rho_{lab}_relocated', r, v, a, b, 15, src)
axb.text(1.9, -.55, 'Shade (June)', color=SHD, fontsize=7.5)
axb.text(1.9, -.75, 'SVF (S)', color=SVF, fontsize=7.5)
axb.text(30, -.95, 'no relocation\npossible at 30 m', ha='center', fontsize=7.5, color='#555555')
for v in [0]: axb.axhline(v, color='#999999', ls='--', lw=.8)
logx(axb, R3); band(axb); clean(axb); axb.set_ylim(-1.05, 1.08)
axb.set_ylabel('Spearman ρ vs 0.5 m (95% CI)', labelpad=3)
axb.set_title('(b) Street ranking', loc='left', pad=5)

# (c) top-5 overlap bars + regret
xi = np.arange(3)
for k, (season, df, col, src) in enumerate([('June', pt(shv2, 'all_points'), JUN, 'shade_metrics_v2.csv'), ('December', pt(dec, 'all_points'), DEC, 'shade_dec_metrics.csv')]):
    ov = [int(str(df.loc[r, 'top5_most_shaded']).split('/')[0]) for r in R3]
    axc.bar(xi + (k - .5) * .34, ov, width=.32, color=col, alpha=.55, edgecolor=DARK, lw=.4)
    for r, v in zip(R3, ov): rec('c', f'top5_most_shaded_overlap_{season}', r, v, src=src)
axc.set_ylim(0, 5.6); axc.set_yticks(range(6)); axc.set_xticks(xi, labels=['1', '5', '30']); axc.set_xlim(-.6, 2.6)
axc.set_xlabel('Resolution (m)', labelpad=3); axc.set_ylabel('Correct picks in top 5 (bars)', labelpad=3); clean(axc)
axr = axc.twinx()
for season, col in [('June', JUN), ('December', DEC)]:
    d = reg[(reg.season == season) & (reg.policy == 'all_points')].set_index('res_m')
    y = [d.loc[r, 'regret_most_shaded_pct'] for r in R3]
    axr.plot(xi, y, '-o', color=col, lw=2, ms=3.5, mec=DARK, mew=.4)
    for r, v in zip(R3, y): rec('c', f'regret_most_shaded_k5_pct_{season}', r, v, src='regret_existing.csv')
axr.set_ylim(0, 45); axr.set_ylabel('Regret, k = 5 (%) (lines)', labelpad=3); axr.tick_params(labelsize=8, pad=2, length=3)
axr.spines[['top']].set_visible(False)
axc.set_title('(c) Street selection', loc='left', pad=5)

# (d) fair targeted-upgrade test
S = [0, 5, 10, 20]
base = fair[(fair.stat == 'value') & (fair.model == 'hybrid_00pct') & (fair.policy == 'all_points')].set_index('eval_set')
cost = {0: 0}
for ax, ev, col_metric, lab, ylim in [(axd1, 'B15', 'regret_k5_most_shaded_pct', 'd-i  15 checkpoints, k = 5', (0, 45)),
                                      (axd2, 'R200', 'regret_k20_most_shaded_pct', 'd-ii  200 held-out points, k = 20', (0, 8))]:
    m = [base.loc[ev, col_metric]]; mean = [base.loc[ev, col_metric]]; mn = [mean[0]]; mx = [mean[0]]
    rec('d', f'regret_{ev}_all_5m_on_0p5m_grid', 0, m[0], src='hybrid_fair_metrics.csv')
    for s in S[1:]:
        q = lambda stat, model: fair[(fair.stat == stat) & (fair.model == model) & (fair.eval_set == ev) & (fair.policy == 'all_points')].iloc[0]
        mv = q('value', f'morph_{s:02d}pct'); cost[s] = mv.cost_eur_vexcel_up42_5p5cm
        m.append(mv[col_metric]); mean.append(q('mean', f'random_{s:02d}pct')[col_metric])
        mn.append(q('min', f'random_{s:02d}pct')[col_metric]); mx.append(q('max', f'random_{s:02d}pct')[col_metric])
        rec('d', f'regret_{ev}_morphology', s, m[-1], src='hybrid_fair_metrics.csv')
        rec('d', f'regret_{ev}_random_mean_min_max', s, mean[-1], mn[-1], mx[-1], 20, 'hybrid_fair_metrics.csv')
    ax.fill_between(S, mn, mx, color='#BDBDBD', alpha=.45, lw=0)
    ax.plot(S, mean, '--', color='#6D6D6D', lw=1.4, marker='s', ms=3)
    ax.plot(S, m, '-o', color=DARK, lw=2, ms=3.5)
    ax.axhline(0, color=GREY, ls=':', lw=1)
    ax.set_xlim(-1, 21); ax.set_ylim(*ylim); clean(ax)
    ax.text(.02, .97, lab, transform=ax.transAxes, fontsize=7.5, va='top')
    ax.set_ylabel('Regret (%)', labelpad=3)
axd1.set_xticks(S, labels=[]); axd1.set_title('(d) Fair test: targeted upgrade', loc='left', pad=5)
axd2.set_xticks(S, labels=[f'{s}%\n€{cost[s]:.0f}' if s else '0%\n€0' for s in S])
axd2.set_xlabel('Area upgraded to 0.5 m (illustrative cost)', labelpad=2)

handles = [Line2D([], [], color=JUN, lw=2, marker='o', ms=3.5, label='June'),
           Line2D([], [], color=DEC, lw=2, marker='o', ms=3.5, label='December'),
           Line2D([], [], color=SVF, lw=2, marker='o', ms=3.5, label='SVF (S)'),
           Line2D([], [], color='#777777', ls='', marker='o', mfc='white', mew=1.2, ms=4.5, label='Relocated / 0.5 m grid'),
           Patch(facecolor='#BDBDBD', alpha=.6, label='Break 1–5 m / random range'),
           Line2D([], [], color=DARK, lw=2, marker='o', ms=3.5, label='Morphology rule'),
           Line2D([], [], color='#6D6D6D', lw=1.4, ls='--', marker='s', ms=3, label='Random mean (20 seeds)'),
           Line2D([], [], color=GREY, ls=':', lw=1, label='All 0.5 m (regret 0)')]
fig.legend(handles=handles, loc='lower center', bbox_to_anchor=(.5, .005), ncol=4, frameon=False, fontsize=8,
           handlelength=1.6, columnspacing=1.2, handletextpad=.4)
for ext in ('png', 'pdf', 'svg'):
    fig.savefig(OUT / f'figure2_pilot_v1.{ext}', dpi=300)
pd.DataFrame(rows).to_csv(OUT / 'figure2_pilot_v1_data.csv', index=False)
print('saved', len(rows), 'rows')
