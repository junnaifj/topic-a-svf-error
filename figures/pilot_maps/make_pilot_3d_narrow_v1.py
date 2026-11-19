#!/usr/bin/env python3
"""Pilot map B (v1, 2 Nov 2026): oblique 3D view of one narrow-street checkpoint at 0.5 m vs 5 m.
Inputs: 0.5 m CEDD 2020 DSM/DTM over the 990 x 990 m domain (EPSG:2326, upper-left 835017.5, 820522.5)
and the 5 m valid-only block mean of that DSM (same rule as src/p5_block_mean.py; 10x10 pixel blocks from
the domain origin). Observer z = DTM(0.5 m) + 1.5 m. Point coordinates: tables/observer_relocation.csv
(x_old, y_old). Burial flags cross-checked against observer_relocation.csv 'buried' (all 15 B points agree
at 1, 5 and 30 m) and class means against tables/table_1_dsm_errors.csv (B_narrow, 5 m bias 8.468 m).
Style: DejaVu Sans 8-10 pt, 16 cm wide, 300 dpi, palette as make_context_maps.py.
Run: python make_pilot_3d_narrow_v1.py --dsm05 DSM --dtm05 DTM [--dsm5 DSM5] --points observer_relocation.csv --out DIR
"""
import argparse, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
from matplotlib.lines import Line2D

ap = argparse.ArgumentParser()
ap.add_argument('--dsm05'); ap.add_argument('--dtm05'); ap.add_argument('--dsm5', default=None)
ap.add_argument('--points'); ap.add_argument('--out'); ap.add_argument('--pid', default='B_narrow_02')
ap.add_argument('--half', type=float, default=60.0)
a = ap.parse_args()
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'axes.titlesize': 10, 'axes.titleweight': 'bold',
                     'pdf.fonttype': 42, 'svg.fonttype': 'none', 'savefig.facecolor': 'white'})
X0, Y0, PX = 835017.5, 820522.5, 0.5
NARROW, ACC, DARK, GREY = '#9C8DC1', '#C77D9B', '#333333', '#888888'


def load(p):
    if p.endswith('.npy'): return np.load(p)
    import rasterio
    with rasterio.open(p) as s:
        z = s.read(1).astype('f8'); nd = s.nodata
        assert abs(s.transform.c - X0) < 1e-6 and abs(s.transform.f - Y0) < 1e-6, s.transform
    if nd is not None: z[z == nd] = np.nan
    return z

d05, t05 = load(a.dsm05), load(a.dtm05)
if a.dsm5: d5 = load(a.dsm5)
else:
    n = d05.shape[0] // 10; d5 = np.nanmean(d05[:n * 10, :n * 10].reshape(n, 10, n, 10), axis=(1, 3))
d5up = np.kron(d5, np.ones((10, 10)))  # 5 m cells drawn on 0.5 m support (no interpolation)
pts = pd.read_csv(a.points); p = pts[(pts.point_id == a.pid) & (pts.res_m == 5)].iloc[0]
c, r = int((p.x_old - X0) / PX), int((Y0 - p.y_old) / PX)
zobs = t05[r, c] + 1.5; s05, s5 = d05[r, c], d5up[r, c]
h = int(a.half / PX); W = slice(r - h, r + h), slice(c - h, c + h)
A, Bz = d05[W], d5up[W]
xs = (np.arange(2 * h) - h + .5) * PX; ys = -xs  # metres from point, east/north positive
XX, YY = np.meshgrid(xs, ys)
zmax = np.nanmax([A.max(), Bz.max()]); norm = Normalize(0, np.ceil(zmax / 10) * 10)
cmap = plt.get_cmap('Greys')
vals = dict(point=a.pid, x=p.x_old, y=p.y_old, dtm05=t05[r, c], z_obs=zobs, dsm05_at_point=s05, dsm5_at_point=s5,
            rise_5m_minus_0p5m=s5 - s05, burial_depth_5m=s5 - zobs, buried_flag_repo=bool(p.buried),
            relocation_displacement_m=p.displacement_m, window_m=2 * a.half)

fig = plt.figure(figsize=(16 / 2.54, 13 / 2.54), dpi=300)
axs = [fig.add_axes([-.045, .33, .51, .60], projection='3d', computed_zorder=False),
       fig.add_axes([.465, .33, .53, .60], projection='3d', computed_zorder=False)]
for ax, Z, lab in [(axs[0], A, '(a) 0.5 m reference DSM'), (axs[1], Bz, '(b) 5 m block-mean DSM')]:
    fc = cmap(.25 + .6 * norm(Z))
    ax.plot_surface(XX, YY, Z, facecolors=fc, ccount=2 * h, rcount=2 * h, linewidth=0,
                    antialiased=False, shade=True, rasterized=True, zorder=1)
    zs = s05 if Z is A else s5
    ax.plot([0, 0], [0, 0], [t05[r, c], norm.vmax], color=ACC, lw=1.1, zorder=5)
    ax.scatter([0], [0], [zobs], s=26, color=ACC, edgecolor=DARK, linewidth=.6, depthshade=False, zorder=6)
    ax.set_xlim(-a.half, a.half); ax.set_ylim(-a.half, a.half); ax.set_zlim(0, norm.vmax)
    ax.set_box_aspect((1, 1, norm.vmax / (2 * a.half)))  # 1:1, no vertical exaggeration
    ax.view_init(elev=42, azim=-58)
    ax.set_xticks([-40, 0, 40]); ax.set_yticks([-40, 0, 40]); ax.set_zticks(range(0, int(norm.vmax) + 1, 20))
    ax.set_xlabel('E (m)', labelpad=-6); ax.set_ylabel('N (m)', labelpad=-6); ax.set_zlabel('z (m)' if Z is Bz else '', labelpad=-7)
    ax.tick_params(labelsize=6.5, pad=-2)
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.pane.set_facecolor('white'); axis.pane.set_edgecolor('#DDDDDD'); axis._axinfo['grid']['color'] = '#EEEEEE'
fig.text(.01, .975, '(a) 0.5 m reference DSM', fontsize=9.5, fontweight='bold', va='top')
fig.text(.50, .975, '(b) 5 m block-mean DSM', fontsize=9.5, fontweight='bold', va='top')
fig.text(.02, .925, va='top', s=f'Observer {zobs:.1f} m (DTM + 1.5 m)\nsurface at point {s05:.1f} m: open air',
              fontsize=7, color=DARK)
fig.text(.51, .925, va='top', s=f'Surface at point {s5:.1f} m:\nobserver {s5 - zobs:.1f} m inside the surface',
              fontsize=7, color=ACC)

# (c) E-W profile through the point
ax = fig.add_axes([.09, .085, .86, .18])
ax.fill_between(xs, 0, A[h], color='#BDBDBD', lw=0, step='mid', label='0.5 m DSM')
ax.step(xs, Bz[h], where='mid', color=NARROW, lw=1.4, label='5 m DSM')
ax.plot(xs, t05[r, c - h:c + h], color=GREY, lw=.7, ls=':', label='0.5 m DTM')
ax.plot([0], [zobs], 'o', color=ACC, mec=DARK, mew=.6, ms=4.5, label='Observer (DTM + 1.5 m)')
ax.annotate('', xy=(1.2, s5), xytext=(1.2, zobs), arrowprops=dict(arrowstyle='<->', color=ACC, lw=.8))
ax.text(2.2, (s5 + zobs) / 2, f'{s5 - zobs:.1f} m', color=ACC, fontsize=7.5, va='center', bbox=dict(fc='white', ec='none', alpha=.85, pad=1))
ax.set_xlim(-a.half, a.half); ax.set_ylim(0, norm.vmax)
ax.set_xlabel('Distance west–east from checkpoint (m)', labelpad=2); ax.set_ylabel('z (m)', labelpad=2)
ax.spines[['top', 'right']].set_visible(False); ax.tick_params(labelsize=7.5, length=3, pad=2)
ax.set_title('(c) West–east profile through the checkpoint', loc='left', pad=4, fontsize=9.5)
ax.legend(frameon=False, fontsize=7, ncol=4, loc='upper left', bbox_to_anchor=(0, 1.02), handlelength=1.5)
for ext in ('png', 'pdf', 'svg'):
    fig.savefig(f'{a.out}/pilot_map_b_3d_narrow_v1.{ext}', dpi=300)
pd.Series(vals).to_csv(f'{a.out}/pilot_map_b_3d_narrow_v1_values.csv', header=['value'])
print(pd.Series(vals))
