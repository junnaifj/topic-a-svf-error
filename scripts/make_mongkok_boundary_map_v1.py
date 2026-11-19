#!/usr/bin/env python3
"""Mong Kok boundary / locator map v1 (16 x 9 cm journal figure).

Run from the repository root:
    .venv/bin/python scripts/make_mongkok_boundary_map_v1.py

(a) Hong Kong context: Natural Earth 1:10m land v5.1.1 (public domain).
(b) Mong Kok Outline Zoning Plan S/K3/38 planning-scheme boundary (Town Planning
    Board, Digital Planning Data of Statutory Plans, via CSDI / DATA.GOV.HK),
    the 990 x 990 m pilot domain, the reporting core and the 30 checkpoints,
    over a hillshade of the CEDD 2020 LiDAR DSM (no Google or other imagery).
The boundary JSON is read from the local cache (materials_local/, gitignored);
if absent it is fetched once by make_mongkok_checkpoint_map.boundary().
All inputs are read-only. Outputs: figures/mongkok_boundary_map_v1.png/.pdf.
"""
from __future__ import annotations
import json
import sys
import zipfile
import struct
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_mongkok_checkpoint_map as m5  # noqa: E402  (boundary, hillshade, points)
import make_context_maps as ctx  # noqa: E402  (clip_ring, TO_GRID, geo_bounds)

import numpy as np  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import PathPatch, Rectangle  # noqa: E402
from matplotlib.path import Path as MPath  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

ROOT = m5.ROOT
W_CM, H_CM = 16.0, 9.0
FS = 6.5
OUT = ROOT/'figures/mongkok_boundary_map_v1'
OZP = '#D55E00'; A_C = '#E69F00'; B_C = '#0072B2'
LAND, WATER = '#EDEDED', '#D6E4EE'


def cm_axes(fig, x, y, w, h):
    return fig.add_axes([x/W_CM, y/H_CM, w/W_CM, h/H_CM])


def land_rings():
    """Read Natural Earth land rings near HK without rewriting any receipt."""
    with zipfile.ZipFile(ROOT/'materials_local/sources/ne_10m_land.zip') as zf:
        shp = zf.read(next(n for n in zf.namelist() if n.endswith('.shp')))
    rings, off = [], 100
    while off < len(shp):
        _, words = struct.unpack_from('>2i', shp, off)
        rec = shp[off+8:off+8+words*2]; off += 8+words*2
        if struct.unpack_from('<i', rec)[0] != 5:
            continue
        w, s, e, n = struct.unpack_from('<4d', rec, 4)
        if e < 112.5 or w > 115 or n < 21.5 or s > 23.7:
            continue
        nparts, npts = struct.unpack_from('<2i', rec, 36)
        parts = struct.unpack_from('<'+str(nparts)+'i', rec, 44)
        xy = np.frombuffer(rec, dtype='<f8', count=2*npts, offset=44+4*nparts).reshape(-1, 2)
        for a, b in zip(parts, [*parts[1:], npts]):
            c = ctx.clip_ring(xy[a:b])
            if len(c) >= 3:
                rings.append(np.column_stack(ctx.TO_GRID.transform(c[:, 0], c[:, 1])))
    return rings


def poly_patch(rings, **kw):
    paths = [MPath(np.r_[r, r[:1]], [MPath.MOVETO]+[MPath.LINETO]*(len(r)-1)+[MPath.CLOSEPOLY]) for r in rings]
    return PathPatch(MPath.make_compound_path(*paths), **kw)


def north(ax, x=0.93, y=0.86, size=FS+0.5):
    ax.annotate('N', xy=(x, y+0.1), xytext=(x, y), xycoords='axes fraction', ha='center', va='center',
                fontsize=size, fontweight='bold',
                arrowprops=dict(arrowstyle='-|>', lw=0.8, color='#222222', shrinkA=0, shrinkB=0),
                bbox=dict(fc='white', ec='none', alpha=0.8, pad=0.6))


def scalebar(ax, length, label, fx=0.05, fy=0.05):
    x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim()
    x = x0 + fx*(x1-x0); y = y0 + fy*(y1-y0); h = 0.012*(y1-y0)
    for i in range(2):
        ax.add_patch(Rectangle((x+i*length/2, y), length/2, h, fc='#222222' if i == 0 else 'white',
                               ec='#222222', lw=0.5, zorder=8))
    ax.text(x, y+2.2*h, '0', ha='center', va='bottom', fontsize=FS, zorder=8)
    ax.text(x+length, y+2.2*h, label, ha='center', va='bottom', fontsize=FS, zorder=8)


def style_axes(ax):
    ax.set_aspect('equal'); ax.ticklabel_format(style='plain', useOffset=False)
    ax.tick_params(labelsize=FS, length=2, pad=1.5, width=0.5)
    for s in ax.spines.values():
        s.set_linewidth(0.5); s.set_color('#555555')


def km_ticks(ax, xs, ys):
    ax.set_xticks(xs, labels=[f'{v/1000:g}' for v in xs])
    ax.set_yticks(ys, labels=[f'{v/1000:g}' for v in ys])
    ax.set_yticklabels(ax.get_yticklabels(), rotation=90, va='center')


def main():
    spec = json.loads((ROOT/'config/domain_spec.json').read_text())
    DB, CB = spec['bounds'], spec['core_bounds']
    assert DB == [835017.5, 819532.5, 836007.5, 820522.5]
    inputs = [ROOT/'config/domain_spec.json', ROOT/'data/verification/checkpoints_verification.csv',
              ROOT/'data/processed/cedd2020_dsm_mosaic_0p5m.tif', m5.CACHE,
              ROOT/'materials_local/sources/ne_10m_land.zip']
    before = {p: m5.sha(p) for p in inputs}
    attrs, rings, bb, area = m5.boundary()
    points = m5.read_points()
    poly = MPath(rings[0])
    assert all(poly.contains_point((p['x_2326'], p['y_2326'])) for p in points)
    view = [bb[0]-120, bb[1]-110, bb[2]+120, bb[3]+90]
    shade, cover = m5.hillshade(view)
    land = land_rings()

    with plt.rc_context({'font.family': 'DejaVu Sans', 'font.size': FS, 'pdf.fonttype': 42,
                         'axes.linewidth': 0.5, 'savefig.facecolor': 'white'}):
        fig = plt.figure(figsize=(W_CM/2.54, H_CM/2.54), dpi=300)

        # ---- (b) main map, placed first so (a) can match its height ----
        bw = 8.6; bh = bw*(view[3]-view[1])/(view[2]-view[0])
        bx, by = 7.0, 1.35
        axb = cm_axes(fig, bx, by, bw, bh)
        axb.set_facecolor('#F4F4F4')
        axb.imshow(shade, extent=[cover[0], cover[2], cover[1], cover[3]], origin='upper', cmap='gray',
                   vmin=0, vmax=1, alpha=0.85, interpolation='bilinear', zorder=0)
        # Fade everything outside the OZP boundary so the planning area reads first.
        outer = np.array([[view[0], view[1]], [view[2], view[1]], [view[2], view[3]], [view[0], view[3]]])
        axb.add_patch(poly_patch([outer, rings[0][::-1]], fc='white', ec='none', alpha=0.5, zorder=1))
        axb.add_patch(poly_patch(rings, fc='none', ec=OZP, lw=1.3, zorder=4))
        axb.add_patch(Rectangle((DB[0], DB[1]), DB[2]-DB[0], DB[3]-DB[1], fill=False, ec='#111111', lw=0.9, zorder=5))
        axb.add_patch(Rectangle((CB[0], CB[1]), CB[2]-CB[0], CB[3]-CB[1], fill=False, ec='#111111', lw=0.8,
                                ls=(0, (3, 2)), zorder=5))
        for grp, mk, col, sz in [('A', '^', A_C, 9), ('B', 'o', B_C, 7)]:
            sel = [p for p in points if p['group'] == grp]
            axb.scatter([p['x_2326'] for p in sel], [p['y_2326'] for p in sel], marker=mk, s=sz, c=col,
                        edgecolors='#111111', linewidths=0.35, zorder=6)
        axb.set_xlim(view[0], view[2]); axb.set_ylim(view[1], view[3]); style_axes(axb)
        km_ticks(axb, [834500, 835000, 835500, 836000], [819500, 820000, 820500])
        axb.set_xlabel('Easting (km), EPSG:2326', fontsize=FS, labelpad=1)
        axb.set_ylabel('Northing (km)', fontsize=FS, labelpad=1)
        axb.text(DB[0]+8, DB[3]-10, '990 m domain', fontsize=FS, va='top', ha='left', zorder=7,
                 bbox=dict(fc='white', ec='none', alpha=0.8, pad=0.5))
        north(axb, x=0.95, y=0.06); scalebar(axb, 200, '200 m', fx=0.04, fy=0.04)
        axb.set_title('(b) Mong Kok planning-scheme area and pilot domain', fontsize=FS+1,
                      fontweight='bold', loc='left', pad=3)
        handles = [Line2D([], [], color=OZP, lw=1.3, label=f"Mong Kok OZP boundary ({attrs['PLAN_NO']})"),
                   Line2D([], [], color='#111111', lw=0.9, label='Pilot domain (990 × 990 m)'),
                   Line2D([], [], color='#111111', lw=0.8, ls=(0, (3, 2)), label='Reporting core (501.5 × 499 m)'),
                   Line2D([], [], ls='', marker='^', mfc=A_C, mec='#111111', mew=0.35, ms=3.6,
                          label='A: surface diagnostics (15)'),
                   Line2D([], [], ls='', marker='o', mfc=B_C, mec='#111111', mew=0.35, ms=3.2,
                          label='B: footway receptors (15)')]

        # ---- (a) Hong Kong context ----
        hk = ctx.geo_bounds(113.83, 22.15, 114.44, 22.57)
        aw = 5.3; ah = aw*(hk[3]-hk[1])/(hk[2]-hk[0])
        axa = cm_axes(fig, 0.95, by+bh-ah, aw, ah)
        axa.set_facecolor(WATER)
        axa.add_patch(poly_patch(land, fc=LAND, ec='#9A9A9A', lw=0.3, zorder=1))
        axa.add_patch(poly_patch(rings, fc=OZP, ec=OZP, lw=0.6, zorder=3))
        axa.add_patch(Rectangle((view[0], view[1]), view[2]-view[0], view[3]-view[1], fill=False,
                                ec='#111111', lw=0.6, zorder=4))
        axa.set_xlim(hk[0], hk[2]); axa.set_ylim(hk[1], hk[3]); style_axes(axa)
        axa.set_xticks([]); axa.set_yticks([])
        for label, lon, lat in [('Kowloon', 114.19, 22.335), ('Hong Kong\nIsland', 114.20, 22.235),
                                ('New Territories', 114.12, 22.43), ('Lantau', 113.95, 22.255)]:
            axa.text(*ctx.TO_GRID.transform(lon, lat), label, ha='center', va='center', fontsize=FS,
                     color='#555555', zorder=5)
        mk = ((view[0]+view[2])/2, view[3])
        axa.annotate('Mong Kok', mk, xytext=(-16, 14), textcoords='offset points', fontsize=FS,
                     fontweight='bold', ha='right', color='#111111', zorder=6,
                     arrowprops=dict(arrowstyle='-', lw=0.5, color='#111111', shrinkA=1, shrinkB=1))
        north(axa, x=0.92, y=0.82); scalebar(axa, 10000, '10 km', fx=0.06, fy=0.06)
        axa.set_title('(a) Hong Kong context', fontsize=FS+1, fontweight='bold', loc='left', pad=3)
        # Legend for (b) sits under the context map.
        fig.legend(handles=handles, loc='upper left', bbox_to_anchor=(0.95/W_CM, (by+bh-ah-0.25)/H_CM),
                   frameon=False, fontsize=FS, handlelength=1.8, handletextpad=0.5, labelspacing=0.45,
                   borderpad=0, borderaxespad=0)

        note = (f"Boundary: Mong Kok OZP {attrs['PLAN_NO']} planning-scheme area, Town Planning Board digital planning data "
                "(CSDI / DATA.GOV.HK).\nNot a district boundary. Coastline: Natural Earth 1:10m (public domain). "
                "Hillshade: CEDD 2020 LiDAR DSM. EPSG:2326.")
        fig.text(0.95/W_CM, 0.12/H_CM, note, fontsize=FS, color="#444444", va='bottom', linespacing=1.3)

        fig.canvas.draw(); rend = fig.canvas.get_renderer()
        from matplotlib.text import Text
        texts = [t for t in fig.findobj(Text) if t.get_visible() and t.get_text().strip()]
        bad = [t.get_text() for t in texts if (b := t.get_window_extent(rend)).x0 < 0 or b.y0 < 0
               or b.x1 > fig.bbox.width or b.y1 > fig.bbox.height]
        assert not bad, bad
        fig.savefig(OUT.with_suffix('.png'), dpi=300, metadata={'Software': 'Matplotlib; Mong Kok map v1'})
        fig.savefig(OUT.with_suffix('.pdf'), metadata={'Title': 'Mong Kok boundary map v1',
                                                        'CreationDate': None, 'ModDate': None})
        plt.close(fig)
    assert all(m5.sha(p) == h for p, h in before.items())
    print(f"Boundary {attrs['PLAN_NO']} ({attrs['NAME_ENG']}), area {area/1e6:.3f} km2; 30/30 points inside;"
          f" min text {min(t.get_fontsize() for t in texts):g} pt; inputs unchanged")


if __name__ == '__main__':
    main()
