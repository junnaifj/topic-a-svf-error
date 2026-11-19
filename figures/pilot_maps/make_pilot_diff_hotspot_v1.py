#!/usr/bin/env python3
"""Pilot map A (v1, 2 Nov 2026): where a 5 m DSM overstates sun. Sunlit-fraction difference (5 m minus 0.5 m),
09:00-17:00 local, 21 June and 21 December, UMEP Daily Shadow Pattern (30 min steps, 17 steps, no vegetation).
Inputs: Shadow_YYYYMMDD_HHMM_LST.tif folders for 0p5m and 5m (data/processed/shade/{tag}/ layout), 0.5 m DSM/DTM,
tables/observer_relocation.csv (B point x_old, y_old, 5 m 'buried'), tables/shade_points.csv,
tables/shade_dec_points.csv (sunlit_raw), tables/regret_existing.csv, tables/shade_metrics_v2.csv,
tables/shade_dec_metrics.csv (checks only). Core extent from config/domain_spec.json.
Display: difference shown on ground pixels only (0.5 m nDSM < 2.5 m); built pixels (nDSM >= 2.5 m) drawn flat grey
over a faint 0.5 m DSM hillshade (azimuth 315, altitude 45). 5 m values are mapped to the 0.5 m support by
nearest-cell repetition (no interpolation). Top-5 ties broken by stable sort on point_id, as in
scripts/shade_extract_metrics.py regret_pct().
"""
import argparse, glob, re, numpy as np, pandas as pd, rasterio
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm, LightSource
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

ap = argparse.ArgumentParser()
ap.add_argument('--shade0p5'); ap.add_argument('--shade5'); ap.add_argument('--dsm05'); ap.add_argument('--dtm05')
ap.add_argument('--tables'); ap.add_argument('--out')
a = ap.parse_args()
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'axes.titlesize': 10, 'axes.titleweight': 'bold',
                     'pdf.fonttype': 42, 'svg.fonttype': 'none', 'savefig.facecolor': 'white'})
X0, Y0 = 835017.5, 820522.5
CORE = (835257.5, 819783.5, 835759.0, 820282.5)
SHADE_C, SUN_C, DARK, BUILT = '#7A9CC6', '#C77D9B', '#333333', '#D9D9D9'
CMAP = LinearSegmentedColormap.from_list('v0div', ['#4F79AD', SHADE_C, '#FFFFFF', SUN_C, '#9E4A6E'])
NORM = TwoSlopeNorm(0, -.6, .6)  # colour saturates beyond ±0.6 (colourbar extends)
T = a.tables


def sunlit(folder, day):
    fs = sorted(f for f in glob.glob(f'{folder}/Shadow_{day}_*_LST.tif')
                if '0900' <= re.search(r'_(\d{4})_LST', f).group(1) <= '1700')
    assert len(fs) == 17, (folder, day, len(fs))
    acc = None
    for f in fs:
        with rasterio.open(f) as s:
            b = s.read(1).astype('f8'); res = s.res[0]
            assert abs(s.transform.c - X0) < 1e-6 and abs(s.transform.f - Y0) < 1e-6
        acc = b if acc is None else acc + b
    return acc / 17, res


def core_win(res):
    return (slice(int(round((Y0 - CORE[3]) / res)), int(np.ceil((Y0 - CORE[1]) / res))),
            slice(int(round((CORE[0] - X0) / res)), int(np.ceil((CORE[2] - X0) / res))))


def read(p):
    with rasterio.open(p) as s:
        z = s.read(1).astype('f8'); z[z == s.nodata] = np.nan; return z

dsm, dtm = read(a.dsm05), read(a.dtm05)
built = (dsm - dtm) >= 2.5
hs = LightSource(azdeg=315, altdeg=45).hillshade(np.nan_to_num(dsm), vert_exag=1, dx=.5, dy=.5)
o = pd.read_csv(f'{T}/observer_relocation.csv'); o5 = o[o.res_m == 5].set_index('point_id')
reg = pd.read_csv(f'{T}/regret_existing.csv')
vals = []
seasons = [('20260621', 'June', 'shade_points.csv', 'shade_metrics_v2.csv'),
           ('20261221', 'December', 'shade_dec_points.csv', 'shade_dec_metrics.csv')]

fig = plt.figure(figsize=(16 / 2.54, 11.0 / 2.54), dpi=300)
axes = [fig.add_axes([.01, .285, .48, .66]), fig.add_axes([.51, .285, .48, .66])]
for ax, (day, season, pcsv, mcsv) in zip(axes, seasons):
    s05, r05 = sunlit(a.shade0p5, day); s5, r5 = sunlit(a.shade5, day)
    # checks against repo tables
    met = pd.read_csv(f'{T}/{mcsv}'); met = met[(met.policy == 'all_points') & (met.sampling == 'point')].set_index('res_m')
    m05, m5 = s05[core_win(r05)].mean(), s5[core_win(r5)].mean()
    assert abs(m05 - met.loc[0.5, 'domain_mean_sunlit']) < 1e-9 and abs(m5 - met.loc[5, 'domain_mean_sunlit']) < 1e-9, (m05, m5)
    f = int(round(r5 / r05)); diff = np.kron(s5, np.ones((f, f)))[:s05.shape[0], :s05.shape[1]] - s05
    W = core_win(r05); D = np.where(built[W], np.nan, diff[W])
    ext = [CORE[0], CORE[0] + D.shape[1] * .5, CORE[3] - D.shape[0] * .5, CORE[3]]
    ax.imshow(hs[W], cmap='gray', vmin=0, vmax=1, alpha=.35, extent=ext, interpolation='nearest', zorder=0)
    ax.imshow(np.where(built[W], 1, np.nan), cmap=LinearSegmentedColormap.from_list('b', [BUILT, BUILT]), alpha=.75,
              extent=ext, interpolation='nearest', zorder=1)
    im = ax.imshow(D, cmap=CMAP, norm=NORM, extent=ext, interpolation='nearest', zorder=2)
    pts = pd.read_csv(f'{T}/{pcsv}'); ref = pts[pts.res_m == 0.5].set_index('point_id').sunlit_raw
    c5 = pts[pts.res_m == 5].set_index('point_id').sunlit_raw
    ids = sorted(ref.index)
    best = sorted(ids, key=lambda i: 1 - ref[i], reverse=True)[:5]
    chosen = sorted(ids, key=lambda i: 1 - c5[i], reverse=True)[:5]
    B = {i: 1 - ref[i] for i in ids}; rg = 100 * (sum(B[i] for i in best) - sum(B[i] for i in chosen)) / sum(B[i] for i in best)
    rr = reg[(reg.season == season) & (reg.policy == 'all_points') & (reg.res_m == 5)].iloc[0]
    assert abs(rg - rr.regret_most_shaded_pct) < 1e-9, (rg, rr)
    # tie-inclusive top-5 (ties shown, not broken): points at or below the 5th-lowest sunlit value
    thr_ref, thr_5 = np.sort(ref.values)[4], np.sort(c5.values)[4]
    top_ref = [i for i in ids if ref[i] <= thr_ref + 1e-12]; top_5 = [i for i in ids if c5[i] <= thr_5 + 1e-12]
    crank = {i: 1 + int((ref.values < ref[i] - 1e-12).sum()) for i in top_ref}
    tied = {i: (np.abs(ref.values - ref[i]) < 1e-12).sum() > 1 for i in top_ref}
    for pid in ids:
        x, y = o5.loc[pid, 'x_old'], o5.loc[pid, 'y_old']; d = c5[pid] - ref[pid]; bur = bool(o5.loc[pid, 'buried'])
        ax.scatter(x, y, s=48, marker='s' if bur else 'o', c=[CMAP(NORM(d))], edgecolors=DARK, linewidths=.8, zorder=5)
        if bur: ax.scatter(x, y, s=10, marker='x', c=DARK, linewidths=.6, zorder=6)
        if pid in top_5: ax.scatter(x, y, s=140, facecolors='none', edgecolors=DARK, linewidths=.7, zorder=4)
        vals.append(dict(season=season, point_id=pid, sunlit_0p5m=ref[pid], sunlit_5m_raw=c5[pid], diff=d,
                         buried_5m=bur, ref_top5_rank_tie_inclusive=(f"{crank[pid]}{'=' if tied[pid] else ''}" if pid in top_ref else ''),
                         in_5m_top5_tie_inclusive=pid in top_5))
    for pid in top_ref:
        x, y = o5.loc[pid, 'x_old'], o5.loc[pid, 'y_old']
        ax.annotate(f"{crank[pid]}{'=' if tied[pid] else ''}", (x, y), xytext=(5, 4), textcoords='offset points',
                    fontsize=7, fontweight='bold', color=DARK, zorder=7, bbox=dict(fc='white', ec='none', alpha=.8, pad=.6))
    ax.add_patch(Rectangle((CORE[0], CORE[1]), CORE[2] - CORE[0], CORE[3] - CORE[1], fill=False, ec=DARK, lw=.8, ls='--', zorder=3))
    ax.set_xlim(CORE[0] - 5, CORE[2] + 5); ax.set_ylim(CORE[1] - 5, CORE[3] + 5); ax.set_aspect('equal')
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values(): sp.set_edgecolor('#888888'); sp.set_linewidth(.6)
    lab = '(a) 21 June' if season == 'June' else '(b) 21 December'
    ax.set_title(lab, loc='left', pad=4)
    gm = np.nanmean(D)
    ax.text(0, -.015, f'Core mean sunlit {m05:.2f} → {m5:.2f} '
            f'(+{100 * (m5 / m05 - 1):.1f}%)\nTop-5 most shaded kept {rr.top5_most_shaded}; regret {rr.regret_most_shaded_pct:.1f}%',
            transform=ax.transAxes, fontsize=7, va='top')
    vals.append(dict(season=season, point_id='CORE', sunlit_0p5m=m05, sunlit_5m_raw=m5, diff=m5 - m05,
                     ground_pixel_mean_diff=gm, regret_k5=rg))
# north arrow + scale bar on (a) only, v0 style
ax = axes[0]
ax.annotate('N', xy=(.94, .95), xytext=(.94, .84), xycoords='axes fraction', ha='center', va='center', fontsize=9,
            fontweight='bold', arrowprops={'arrowstyle': '-|>', 'lw': 1.2, 'color': DARK},
            bbox={'facecolor': 'white', 'alpha': .8, 'edgecolor': 'none', 'pad': 1.5}, zorder=9)
x0 = CORE[2] - 118; y0 = CORE[1] + 12
ax.add_patch(Rectangle((x0 - 6, y0 - 7), 112, 24, fc='white', ec='none', alpha=.85, zorder=8))
ax.plot([x0, x0 + 100], [y0, y0], color=DARK, lw=2.5, zorder=9)
ax.text(x0 + 50, y0 + 3, '100 m', ha='center', va='bottom', fontsize=7.5, zorder=9)
cax = fig.add_axes([.06, .13, .38, .022])
cb = fig.colorbar(im, cax=cax, orientation='horizontal', ticks=[-.6, -.3, 0, .3, .6], extend='both')
cb.set_label('Sunlit fraction, 5 m − 0.5 m (09:00–17:00)', fontsize=7.5, labelpad=2); cb.ax.tick_params(labelsize=7, length=2)
cb.outline.set_linewidth(.5)
h = [Line2D([], [], marker='o', ls='', mfc='white', mec=DARK, ms=5, label='B checkpoint (colour = point difference)'),
     Line2D([], [], marker='s', ls='', mfc='white', mec=DARK, ms=5, label='buried at 5 m (×)'),
     Line2D([], [], marker='$1$', ls='', color=DARK, ms=5, label='0.5 m top-5 most shaded (rank; = tie)'),
     Line2D([], [], marker='o', ls='', mfc='none', mec=DARK, ms=8, label='in 5 m top-5 most shaded (ties incl.)'),
     Patch(fc=BUILT, label='built (nDSM ≥ 2.5 m)')]
fig.legend(handles=h, loc='lower left', bbox_to_anchor=(.52, .045), ncol=1, frameon=False, fontsize=7, handletextpad=.4,
           labelspacing=.3)
fig.text(.01, .015, 'EPSG:2326 · reporting core 500 × 500 m · CEDD 2020 LiDAR · UMEP shadow, no vegetation', fontsize=6.5, color='#555555')
for ext in ('png', 'pdf', 'svg'):
    fig.savefig(f'{a.out}/pilot_map_a_sunlit_diff_v1.{ext}', dpi=300)
pd.DataFrame(vals).to_csv(f'{a.out}/pilot_map_a_sunlit_diff_v1_values.csv', index=False)
print(pd.DataFrame(vals).to_string())
