#!/usr/bin/env python3
"""Pilot figure v3: same data and panels as v2, journal layout (16 x 10.2 cm).

Run from the repository root:
    .venv/bin/python scripts/make_pilot_figure_v3.py

Data loading and every consistency check are reused unchanged from
scripts/make_pilot_figure_v2.py (values read from existing CSV outputs; no SVF
engine is run). Only the layout and styling differ. Inputs and v1/v2 figures
are read-only; this writes figures/pilot_figure_v3.png (300 dpi) and .pdf.
Palette: Okabe-Ito (colour-blind safe). Minimum text size 6.5 pt.
"""
from __future__ import annotations
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_pilot_figure_v2 as v2  # noqa: E402  (sets MPL/GDAL env, imports helpers)

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import Normalize  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.text import Text  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from pypdf import PdfReader  # noqa: E402
from rasterio.transform import array_bounds  # noqa: E402

ROOT = v2.ROOT
W_CM, H_CM = 16.0, 10.2
FS = 6.5          # base / minimum font size (pt)
OUT = ROOT/'figures/pilot_figure_v3'
# Okabe-Ito palette; v2 helpers read this dict, so update it in place.
v2.COLOURS.update({'low': '#CC79A7', 'roof': '#E69F00', 'edge': '#56B4E9',
                   'open': '#0072B2', 'narrow': '#D55E00', 'contrast': '#009E73'})


def cm_axes(fig, x, y, w, h):
    """Add axes from a box given in centimetres (origin bottom-left)."""
    return fig.add_axes([x/W_CM, y/H_CM, w/W_CM, h/H_CM])


def tidy(ax):
    ax.tick_params(axis='both', labelsize=FS, length=2, pad=1.5, width=0.5)
    ax.xaxis.label.set_size(FS); ax.yaxis.label.set_size(FS)
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    leg = ax.get_legend()
    if leg is not None:
        leg.remove()


def legend(ax, handles, loc, **kw):
    ax.legend(handles=handles, loc=loc, fontsize=FS, frameon=False, handlelength=1.4,
              handletextpad=0.4, borderpad=0.15, borderaxespad=0.2, labelspacing=0.25, **kw)


def main():
    before = {name: v2.sha256(ROOT/name) for name in v2.INPUTS}
    frozen = {p: v2.sha256(p) for p in (ROOT/'figures').glob('pilot_figure_v[12].*')}
    points = v2.read_csv('data/verification/checkpoints_verification.csv')
    assert len(points) == 30 and len({p['point_id'] for p in points}) == 30
    samples = v2.read_csv('data/verification/pilot_v1_dsm_points.csv')
    table1 = v2.read_csv('tables/table_1_dsm_errors.csv')
    table2 = v2.read_csv('tables/table_2_svf.csv')
    raw = v2.read_csv('data/verification/svf_points.csv')
    ranking = v2.read_csv('tables/table_3_check.csv')
    reference = v2.read_csv('tables/table_3_svf_screening.csv')
    grids, bounds = v2.map_inputs(points, samples)
    f_n = {float(r['res_m']): int(r['n']) for r in ranking if r['scenario'] == 'F'}

    style = {'font.family': 'DejaVu Sans', 'font.size': FS, 'axes.linewidth': 0.5,
             'pdf.fonttype': 42, 'savefig.facecolor': 'white', 'figure.facecolor': 'white'}
    with plt.rc_context(style):
        fig = plt.figure(figsize=(W_CM/2.54, H_CM/2.54), dpi=300)

        # ---- (a) four DSM grids: 3.25 cm squares + shared colour bar ----
        L, M, GAP, Y0 = 1.25, 3.25, 0.12, 6.5
        norm = Normalize(float(np.nanmin(grids[0.5]['z'])), float(np.nanmax(grids[0.5]['z'])))
        maps = []
        for j, res in enumerate(v2.RESOLUTIONS):
            ax = cm_axes(fig, L + j*(M+GAP), Y0, M, M); maps.append(ax)
            g = grids[res]
            w, s, e, n = array_bounds(*g['z'].shape, g['transform'])
            im = ax.imshow(g['z'], extent=(w, e, s, n), origin='upper', cmap='viridis',
                           norm=norm, interpolation='nearest')
            for grp, mk, fc in [('A', '^', '#FFFFFF'), ('B', 'o', '#FFFFFF')]:
                sel = [p for p in points if p['group'] == grp]
                ax.scatter([float(p['x_2326']) for p in sel], [float(p['y_2326']) for p in sel],
                           marker=mk, s=7 if grp == 'A' else 6, facecolor=fc,
                           edgecolor='#000000', linewidth=0.45, zorder=3)
            ax.set_xlim(bounds[0], bounds[2]); ax.set_ylim(bounds[1], bounds[3])
            ax.set_aspect('equal', adjustable='box')
            ax.text(0.03, 0.97, f'{res:g} m', transform=ax.transAxes, ha='left', va='top',
                    fontsize=FS+0.5, fontweight='bold', color='white',
                    bbox=dict(boxstyle='round,pad=0.18', fc='black', ec='none', alpha=0.55))
            for sp in ax.spines.values():
                sp.set_linewidth(0.5)
            if j == 0:
                ax.set_xticks([835400, 835600]); ax.set_yticks([819800, 820200])
                ax.ticklabel_format(style='plain', useOffset=False)
                ax.tick_params(labelsize=FS, length=2, pad=1.5, width=0.5)
                ax.set_yticklabels(['819 800', '820 200'], rotation=90, va='center')
                ax.set_xticklabels(['835 400', '835 600'])
                ax.set_ylabel('Northing (m)', fontsize=FS, labelpad=1)
                ax.set_xlabel('Easting (m), EPSG:2326', fontsize=FS, labelpad=1, loc='left')
            else:
                ax.set_xticks([]); ax.set_yticks([])
        cax = cm_axes(fig, L + 4*(M+GAP) + 0.05, Y0, 0.16, M)
        cb = fig.colorbar(im, cax=cax)
        cb.set_ticks([0, 100, 200]); cb.outline.set_linewidth(0.5)
        cb.ax.tick_params(labelsize=FS, length=2, pad=1, width=0.5)
        cb.set_label('DSM elevation (m)', fontsize=FS, labelpad=2)
        top = Y0 + M + 0.12
        fig.text(L/W_CM, top/H_CM, '(a) DSM: native 0.5 m and valid-only block means at 1, 5 and 30 m',
                 fontsize=FS+1, fontweight='bold', va='bottom')
        fig.legend(handles=[Line2D([], [], ls='', marker='^', mfc='white', mec='black', mew=0.5, ms=3.6,
                                   label='A: surface diagnostics (n = 15)'),
                            Line2D([], [], ls='', marker='o', mfc='white', mec='black', mew=0.5, ms=3.4,
                                   label='B: footway receptors (n = 15)')],
                   loc='upper right', bbox_to_anchor=((L + 4*M + 3*GAP)/W_CM, (Y0 - 0.1)/H_CM),
                   ncol=2, frameon=False, fontsize=FS, columnspacing=1.2, handletextpad=0.3,
                   borderpad=0, borderaxespad=0)

        # ---- (b)-(e) line panels ----
        PW, PH, PY, PG = 2.75, 3.6, 1.45, 0.86
        axes = [cm_axes(fig, L + j*(PW+PG), PY, PW, PH) for j in range(4)]
        v2.elevation_panel(axes[0], 'A', samples, table1)
        v2.elevation_panel(axes[1], 'B', samples, table1)
        v2.svf_panel(axes[2], raw, table2)
        rho = v2.rank_panel(axes[3], ranking, reference)
        for ax in axes:
            tidy(ax)
        # (e): only resolutions where a ranking exists; F at 30 m is undefined (n = 0).
        axes[3].set_xticks([1, 5, 30], labels=['1', '5', '30']); axes[3].set_xlim(0.8, 40)
        axes[3].set_ylim(-0.3, 1.22); axes[3].set_yticks([0, 0.4, 0.8, 1.0])
        for r, txt in [(1, f'n = {f_n[1]}'), (5, f'n = {f_n[5]}')]:
            yv = next(x['rho'] for x in rho if x['scenario'] == 'F' and x['res_m'] == r)
            axes[3].annotate(txt, (r, yv), xytext=(0, 4), textcoords='offset points',
                             ha='center', va='bottom', fontsize=FS, color='#555555')
        axes[3].text(30, 1.0, 'F: n = 0\n(undefined)', ha='center', va='center', fontsize=FS, color='#555555')
        for ax in axes[:3]:
            ax.set_xlim(0.4, 40)
        axes[0].set_yticks([-40, 0, 40, 80]); axes[1].set_yticks([0, 40, 80, 120])
        axes[0].set_ylabel('Δz vs 0.5 m (m)', fontsize=FS, labelpad=1)
        axes[1].set_ylabel('Δz vs 0.5 m (m)', fontsize=FS, labelpad=1)
        axes[2].set_ylabel('ΔSVF vs 0.5 m', fontsize=FS, labelpad=1)
        axes[3].set_ylabel('Spearman ρ (B ranking)', fontsize=FS, labelpad=1)
        cls = lambda keys: [Line2D([], [], color=v2.COLOURS[k], lw=1.2, marker='o', ms=2.4,
                                   label=k.capitalize()) for k in keys]
        legend(axes[0], cls(['low', 'roof', 'edge']), 'lower left')
        legend(axes[1], cls(['open', 'narrow', 'contrast']), 'upper left')
        legend(axes[2], [Line2D([], [], color='#333333', ls='-', lw=1, label='S'),
                         Line2D([], [], color='#333333', ls='--', lw=1, label='F'),
                         Line2D([], [], color='#333333', marker='x', ls='', ms=3, mew=0.6,
                                label='Buried')], 'upper left')
        legend(axes[3], [Line2D([], [], color='#333333', ls='-', lw=1, marker='o', ms=2.4, label='S'),
                         Line2D([], [], color='#6D6D6D', ls='--', lw=1, marker='s', ms=2.4, label='F')],
               'lower left')
        titles = ['(b) A points: Δz', '(c) B points: Δz', '(d) B points: ΔSVF', '(e) Rank stability']
        for ax, t in zip(axes, titles):
            ax.set_title(t, fontsize=FS+1, fontweight='bold', loc='left', pad=3, x=-0.02)
            ax.set_xlabel('Resolution (m)', fontsize=FS, labelpad=1)
        note = ('Thin lines: points; thick: class means; (d) colours as (c); (e) reference lines at ρ = 0.8 and 0.\n'
                'S: UMEP surface SVF. F: DTM + 1.5 m horizon scan, buried observers excluded. 0.5 m DSM is the reference.')
        fig.text(L/W_CM, 0.12/H_CM, note, fontsize=FS, color='#444444', va='bottom', linespacing=1.3)

        # ---- checks ----
        fig.canvas.draw(); rend = fig.canvas.get_renderer()
        texts = [t for t in fig.findobj(Text) if t.get_visible() and t.get_text().strip()]
        minfs = min(t.get_fontsize() for t in texts)
        assert minfs >= 6.5, minfs
        labels = [m for t in texts for m in re.findall(r'^\(([a-e])\)', t.get_text())]
        assert sorted(labels) == list('abcde'), labels
        out = [t.get_text() for t in texts
               if (b := t.get_window_extent(rend)).x0 < 0 or b.y0 < 0
               or b.x1 > fig.bbox.width or b.y1 > fig.bbox.height]
        assert not out, out
        fig.savefig(OUT.with_suffix('.png'), dpi=300, metadata={'Software': 'Matplotlib; pilot v3'})
        fig.savefig(OUT.with_suffix('.pdf'), metadata={'Title': 'Mong Kok DSM-SVF pilot v3',
                                                        'CreationDate': None, 'ModDate': None})
        plt.close(fig)

    page = PdfReader(OUT.with_suffix('.pdf')).pages[0]
    wcm, hcm = float(page.mediabox.width)/72*2.54, float(page.mediabox.height)/72*2.54
    assert abs(wcm-W_CM) < 1e-6 and abs(hcm-H_CM) < 1e-6
    img = Image.open(OUT.with_suffix('.png'))
    assert all(sha == v2.sha256(ROOT/n) for n, sha in before.items())
    assert all(sha == v2.sha256(p) for p, sha in frozen.items())
    print('Spearman rho (tables/table_3_check.csv, checked vs table_3_svf_screening.csv):')
    for r in rho:
        print(f"  {r['scenario']} {r['res_m']:g} m  n={r['n']:<2}  rho="
              + (f"{r['rho']:.2f}" if r['rho'] is not None else 'undefined'))
    print(f'PASS: labels a-e once; min text {minfs:g} pt; {wcm:g} x {hcm:g} cm; '
          f'PNG {img.size} @ {img.info["dpi"]} dpi; inputs and v1/v2 unchanged')


if __name__ == '__main__':
    main()
