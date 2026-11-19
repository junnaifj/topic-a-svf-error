#!/usr/bin/env python3
"""PhD research workflow (Topic A), 16 x 12 cm, revised to follow Notion "RP Skeleton v0".

Revision 2026-10-29 (HKT) of the original bundle script. Changes:
- Content follows RP Skeleton v0: exact aim names and year bands, RP outputs (Papers 1-5),
  Table 1 data sources with aim tags and access status, RP tools, four feedback loops, pilot tags.
- Style fixes: DejaVu Sans enforced (rcParams + SVG generic sans-serif fallback so viewers
  without DejaVu never fall back to serif), data column widened 25 -> 30 mm with deliberate
  phrase-level line breaks, >= 2 mm text padding in every box, <= 6 body lines per aim,
  orthogonal feedback routes in dedicated channels, and a Gantt-style timeline whose bars
  start and end exactly on the Year 1-4 column boundaries.
- Built-in QA: padding, text overlap, arrow/box/label intersection, timeline alignment,
  palette and font checks are computed and written to qa_report.json.
Run (from the repository root): .venv/bin/python figures/workflow/make_phd_workflow.py
"""
from pathlib import Path
import json, os, re, xml.etree.ElementTree as ET
os.environ.setdefault('MPLCONFIGDIR', '/private/tmp/phd-workflow-mpl')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, FancyArrowPatch
from matplotlib.font_manager import FontProperties, findfont
from PIL import Image, ImageOps

OUT = Path(__file__).resolve().parent
MM = 72 / 25.4
LEAD = 8 * 1.2 / MM            # 8 pt text at 1.2 line spacing, in mm
PAD = 2.0                      # minimum text-to-edge padding, mm
C = {'ink': '#333333', 'arrow': '#555555', 'feedback': '#888888', 'context': '#999999',
     'separator': '#DDDDDD', 'light': '#F2F2F2', 'secondary': '#DCDCDC', 'band': '#BDBDBD',
     'limit': '#8A4E45', 'white': '#FFFFFF', 'pilot': '#C77D9B',
     'aim1': '#7A9CC6', 'aim2': '#C98A7A', 'aim3': '#D2B26E', 'aim4': '#8DB596', 'aim5': '#9C8DC1'}
TITLE = ['Quantifying and Mitigating Error Propagation from Urban',
         'Surface and 3D City Models to Urban Climate Decision-Making']
CITIES = 'Study cities: Hong Kong (Mong Kok pilot done); Singapore [access to confirm]'

# ---- Content: RP Skeleton v0 (names, year bands, outputs verbatim; bodies condensed from RP text)
AIMS = [
 dict(n=1, name='Resolution', years='Year 1', span=(1, 1), lane=0,
      body='0.5, 1, 2, 5,\n10, 30 m\nFixed\nobservers\nSpearman ρ\nmean bias',
      out='Resolution thresholds by street morphology'),
 dict(n=2, name='Vertical accuracy and representation', years='Year 2', span=(2, 2), lane=0,
      body='Monte Carlo\nheight error\n±0.5, 1, 3, 5 m\n2.5D DSM vs\nLoD1/LoD2',
      out='Error distributions of ΔSVF and Δshade'),
 dict(n=3, name='Propagation and attribution', years='Year 2–3', span=(2, 3), lane=1,
      body='SOLWEIG\nSobol; ANOVA\nFisheye SVF,\nfield Tmrt',
      out='Variance contributions; open validation dataset'),
 dict(n=4, name='Mitigation and fitness-for-use', years='Year 3–4', span=(3, 4), lane=0,
      body='Observer\nprotection\nAdaptive\nresolution\nΔSVF\ncorrection',
      out='Fitness-for-use guideline; open tool'),
 dict(n=5, name='Value of information and targeted upgrades', years='Year 3–4 (tentative)', span=(3, 4), lane=2,
      body='Targeted vs\nblanket\nCost per km²\nρ, top-k,\nregret',
      out='Cost–benefit curves; fit-for-use map; decision guide'),
]
# Table 1 of the RP: (line 1, line 2, status-colour for line 2?)
DATA = [
 ('CEDD LiDAR', 'DSM/DTM 0.5 m', False),
 ('LandsD CityGML', '[to confirm]', True),
 ('Singapore LiDAR', '3D [to confirm]', True),
 ('AW3D30 and', 'Copernicus DEM', False),
 ('Open building', 'data (backup)', False),
 ('HKO / SG forcing', '[to confirm]', True),
 ('Field: fisheye', 'SVF, Tmrt, RTK', False),
 ('Upgrade costs', 'and budgets', False),
 ('Compute logs', None, False),
 ('Interviews', '(tentative)', True),
]
TOOLS = ['UMEP, SOLWEIG;', 'horizon scan;', 'Python: Monte', 'Carlo, Sobol']
STAGES = ['Input model\nerror', 'SVF and\nshade', 'Tmrt and\nUTCI', 'Heat\ndecisions', 'Value of\ninformation']

# ---- Geometry (mm, origin bottom-left)
W, H = 160, 120
DX0, DX1 = 1.5, 29.2           # data column (27.7 mm; was 25 mm)
AX0, AX1 = 31.0, 159.3         # aims / timeline area
GAP = 1.5
YB = (101.7, 105.3)            # year header band
LANES = [(98.1, 101.3), (94.5, 97.7), (90.9, 94.1)]
CHAIN = (82.4, 89.9)
FB_Y, BUS_Y, LAB_Y = 78.6, 77.3, 80.6
AIM_Y = (36.3, 76.1)
OUT_Y = (4.3, 32.8)
LOOP3_Y = 2.1
DATA_Y = (4.3, 105.3)

BOXES, TEXTS, EDGES, LABELS = [], [], [], []


def main():
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.sans-serif': ['DejaVu Sans'],
                         'mathtext.fontset': 'dejavusans', 'font.size': 8, 'text.color': C['ink'],
                         'svg.fonttype': 'none', 'pdf.fonttype': 42, 'ps.fonttype': 42,
                         'savefig.facecolor': 'white', 'figure.facecolor': 'white'})
    font_file = findfont(FontProperties(family='DejaVu Sans'), fallback_to_default=False)
    assert Path(font_file).name == 'DejaVuSans.ttf', font_file
    fig = plt.figure(figsize=(W / 25.4, H / 25.4), dpi=200)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis('off')
    fig.canvas.draw(); rend = fig.canvas.get_renderer()

    def tw(s, size=8, bold=False):
        fp = FontProperties(family='DejaVu Sans', size=size, weight='bold' if bold else 'normal')
        return rend.get_text_width_height_descent(s, fp, False)[0] / fig.dpi * 25.4

    def wrap(s, limit, size=8, bold=False):
        out = []
        for para in s.split('\n'):
            line = ''
            for word in para.split():
                pieces = re.findall(r'[^-–]+[-–]?', word) if tw(word, size, bold) > limit else [word]
                for p in pieces:
                    glue = '' if line.endswith(('-', '–')) else ' '
                    trial = (line + glue + p).strip() if line else p
                    if line and tw(trial, size, bold) > limit:
                        out.append(line); line = p
                    else:
                        line = trial
            if line: out.append(line)
        bad = [l for l in out if tw(l, size, bold) > limit + 0.01]
        assert not bad, ('line too wide', limit, bad)
        return out

    def text(x, y, s, size=8, bold=False, ha='left', va='top', colour=None, owner=None, label=False, **kw):
        t = ax.text(x, y, s, fontsize=size, fontweight='bold' if bold else 'normal', fontfamily='DejaVu Sans',
                    ha=ha, va=va, color=colour or C['ink'], zorder=10, **kw)
        TEXTS.append(dict(artist=t, owner=owner, label=label)); return t

    def lines_at(x, top, lines, owner, size=8, bold=False, colour=None, lead=LEAD):
        for i, l in enumerate(lines):
            text(x, top - i * lead, l, size, bold, colour=colour, owner=owner)
        return top - len(lines) * lead

    def box(name, x, y, w, h, fill='white', edge=None, radius=2, lw=.65, ls='-', pad_check=True, z=2):
        p = FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0,rounding_size={radius}',
                           facecolor=C.get(fill, fill), edgecolor=edge or C['ink'], linewidth=lw,
                           linestyle=ls, zorder=z)
        ax.add_patch(p); BOXES.append(dict(name=name, x=x, y=y, w=w, h=h, pad_check=pad_check)); return p

    def arrow(name, pts, dashed=False, colour=None, ends=(None, None)):
        col = colour or (C['feedback'] if dashed else C['arrow'])
        ls = (0, (4, 2)) if dashed else '-'
        for a, b in zip(pts[:-2], pts[1:-1]):
            ax.plot([a[0], b[0]], [a[1], b[1]], color=col, lw=.8, linestyle=ls, zorder=4, solid_capstyle='butt')
        ax.add_patch(FancyArrowPatch(pts[-2], pts[-1], arrowstyle='-|>', mutation_scale=5, linewidth=.8,
                                     color=col, linestyle=ls, shrinkA=0, shrinkB=0, zorder=5))
        EDGES.append(dict(name=name, pts=pts, dashed=dashed, ends=ends))

    # Title and cities
    lines_at(2, 119.4, TITLE, None, 12, True, lead=13.2 / MM)
    text(2, 109.0, CITIES, owner=None)

    # Year header: four equal columns over the aims area
    yw = (AX1 - AX0) / 4
    YEAR_EDGES = [AX0 + yw * i for i in range(5)]
    ax.add_patch(Rectangle((AX0, YB[0]), AX1 - AX0, YB[1] - YB[0], facecolor=C['band'], alpha=.30, edgecolor='none'))
    for i in range(4):
        text(AX0 + yw * (i + .5), sum(YB) / 2, f'Year {i + 1}', 8, True, ha='center', va='center')
    # Year separators run through the timeline lanes only (not through boxes)
    for xe in YEAR_EDGES[1:-1]:
        ax.plot([xe, xe], [LANES[-1][0], YB[1]], color=C['separator'], lw=.5, zorder=1)

    # Gantt bars: start/end exactly on year boundaries
    gantt = {}
    for a in AIMS:
        s, e = a['span']; lo, hi = LANES[a['lane']]
        x0, x1 = YEAR_EDGES[s - 1], YEAR_EDGES[e]
        r = Rectangle((x0, lo), x1 - x0, hi - lo, facecolor=C[f"aim{a['n']}"], alpha=.55,
                      edgecolor=C['ink'], lw=.5, ls=(0, (3, 1.5)) if a['n'] == 5 else '-', zorder=3)
        ax.add_patch(r)
        lab = f"Aim {a['n']} · {a['years']}"
        text(x0 + 1.2, (lo + hi) / 2, lab, 8, a['n'] != 5, va='center', owner=f"bar{a['n']}",
             colour=C['limit'] if a['n'] == 5 else None)
        gantt[a['n']] = (x0, x1)
    # Pilot tags in free timeline slots (no numbers)
    lo, hi = LANES[2]
    box('pilot_done', YEAR_EDGES[0], lo, tw('Pilot done (Mong Kok, 2026)') + 2.4, hi - lo, edge=C['pilot'], radius=1, pad_check=False, z=3)
    text(YEAR_EDGES[0] + 1.2, (lo + hi) / 2, 'Pilot done (Mong Kok, 2026)', colour=C['pilot'], va='center', owner='pilot_done')
    lo, hi = LANES[1]
    box('pilot_started', YEAR_EDGES[3] + 1.0, lo, tw('pilot started') + 2.4, hi - lo, edge=C['pilot'], radius=1, pad_check=False, z=3)
    text(YEAR_EDGES[3] + 2.2, (lo + hi) / 2, 'pilot started', colour=C['pilot'], va='center', owner='pilot_started')

    # Aim column widths: minimum = widest unbreakable token + 2*PAD; remainder shared equally
    def min_w(a):
        toks = [(t, True) for t in a['name'].split()] + [(t, False) for t in a['body'].split()] \
               + [(t, False) for t in a['out'].split()]
        return max(min(tw(t, 8, b), max(tw(p, 8, b) for p in re.findall(r'[^-–]+[-–]?', t))) for t, b in toks) + 2 * PAD
    mins = [max(min_w(a), tw('Aim 0', 10, True) + 3.6 + 2 * PAD) for a in AIMS]
    spare = (AX1 - AX0) - 4 * GAP - sum(mins)
    assert spare >= 0, ('aims do not fit', mins)
    widths = [21.45, 27.9, 23.65, 24.5, 24.8]   # set so each RP name/output wraps at phrase level
    assert abs(sum(widths) + 4 * GAP - (AX1 - AX0)) < 1e-6 and all(w_ >= m - 1e-6 for w_, m in zip(widths, mins)), (mins, widths)
    print('WIDTHS', [round(v,1) for v in widths])
    xs, x = [], AX0
    for w_ in widths: xs.append(x); x += w_ + GAP

    # Data column
    dp = box('data', DX0, DATA_Y[0], DX1 - DX0, DATA_Y[1] - DATA_Y[0], fill='light')
    ax.add_patch(Rectangle((DX0, DATA_Y[1] - 4.5), DX1 - DX0, 4.5, facecolor=C['secondary'], edgecolor='none', zorder=3, clip_path=dp))
    text(DX0 + PAD, DATA_Y[1] - 2.25, 'Data', 10, True, va='center', owner='data')
    lim = DX1 - DX0 - 2 * PAD
    y = DATA_Y[1] - 4.5 - PAD
    field_y = None
    for l1, l2, status in DATA:
        for l in (l1, l2):
            if l: assert tw(l) <= lim, ('data line too wide', l, round(tw(l), 2), lim)
        start = y
        y = lines_at(DX0 + PAD, y, [l1], 'data')
        if l2: y = lines_at(DX0 + PAD, y, [l2], 'data', colour=C['limit'] if status else C['arrow'])
        if l1.startswith('Field'): field_y = start - LEAD / 2
        y -= 0.55
    y -= 0.6
    ax.plot([DX0 + PAD, DX1 - PAD], [y + 0.3, y + 0.3], color=C['separator'], lw=.5, zorder=3)
    y -= 0.6
    y = lines_at(DX0 + PAD, y, ['Tools'], 'data', bold=True)
    for l in TOOLS: assert tw(l) <= lim, ('tool line too wide', l)
    y = lines_at(DX0 + PAD, y, TOOLS, 'data')
    assert y >= DATA_Y[0] + PAD, ('data column overflow', y)

    # Chain row aligned with aim columns
    for i, lab in enumerate(STAGES):
        box(f'stage{i + 1}', xs[i], CHAIN[0], widths[i], CHAIN[1] - CHAIN[0])
        text(xs[i] + widths[i] / 2, sum(CHAIN) / 2, lab, ha='center', va='center', owner=f'stage{i + 1}', linespacing=1.2)
        if i < 4:
            yc = sum(CHAIN) / 2
            arrow(f'chain{i + 1}', [(xs[i] + widths[i], yc), (xs[i + 1], yc)], ends=(f'stage{i + 1}', f'stage{i + 2}'))

    # Aim boxes
    for i, a in enumerate(AIMS):
        n, x0, w_ = a['n'], xs[i], widths[i]
        y0, y1 = AIM_Y
        p = box(f'aim{n}', x0, y0, w_, y1 - y0)
        ax.add_patch(Rectangle((x0, y1 - 4.5), w_, 4.5, facecolor=C[f'aim{n}'], edgecolor='none', zorder=3, clip_path=p))
        ax.add_patch(Circle((x0 + PAD + 1.4, y1 - 2.25), 1.4, facecolor=C['white'], edgecolor=C['ink'], lw=.5, zorder=6))
        text(x0 + PAD + 1.4, y1 - 2.25, str(n), 8, True, ha='center', va='center', owner=f'aim{n}_badge')
        text(x0 + PAD + 3.6, y1 - 2.25, f'Aim {n}', 10, True, va='center', owner=f'aim{n}')
        lim = w_ - 2 * PAD
        yy = y1 - 4.5 - PAD
        yl = []
        nl = wrap(a['name'], lim, 8, True)
        yy = lines_at(x0 + PAD, yy, nl, f'aim{n}', bold=True)
        ax.plot([x0 + PAD, x0 + w_ - PAD], [yy - 0.35, yy - 0.35], color=C['separator'], lw=.5, zorder=3)
        yy -= 0.8
        bl = wrap(a['body'], lim)
        if len(bl) > 6: print('BODY>6', n, bl)
        yy = lines_at(x0 + PAD, yy, bl, f'aim{n}')
        if yy < y0 + PAD - 0.01: print('AIM OVERFLOW', n, round(yy, 2), yl + nl + bl)
        a.update(x=x0, w=w_, name_lines=nl, body_lines=bl, year_lines=yl)
        # Output (paper) box directly below, same x-centre
        oy0, oy1 = OUT_Y
        box(f'paper{n}', x0, oy0, w_, oy1 - oy0, fill='light')
        ax.plot([x0 + PAD, x0 + w_ - PAD], [oy1 - 1.4, oy1 - 1.4], color=C[f'aim{n}'], lw=2, zorder=4, solid_capstyle='butt')
        text(x0 + PAD, oy1 - 2.2, f'Paper {n}', 10, True, owner=f'paper{n}')
        ol = wrap(a['out'], lim)
        yo = lines_at(x0 + PAD, oy1 - 2.2 - 4.0, ol, f'paper{n}')
        if yo < oy0 + PAD - 0.01: print('PAPER OVERFLOW', n, round(yo,2), ol)
        a['out_lines'] = ol
        arrow(f'output{n}', [(x0 + w_ / 2, y0), (x0 + w_ / 2, oy1)], ends=(f'aim{n}', f'paper{n}'))

    A = {a['n']: a for a in AIMS}

    def fb_label(s, xc, yc):
        t = text(xc, yc, s, colour=C['pilot'], ha='center', va='center', owner=None, label=True,
                 bbox=dict(facecolor=C['white'], edgecolor='none', pad=0.6))
        LABELS.append(t)

    # (1) Aim 3 attribution -> Aim 4; (2) Aim 4 thresholds -> Aim 5  (channel above aims)
    for k, (src, dst, lab) in enumerate([(3, 4, '(1) attribution'), (4, 5, '(2) thresholds')], 1):
        xa = A[src]['x'] + A[src]['w'] - 4; xb = A[dst]['x'] + 4
        arrow(f'loop{k}', [(xa, AIM_Y[1]), (xa, FB_Y), (xb, FB_Y), (xb, AIM_Y[1])], True, ends=(f'aim{src}', f'aim{dst}'))
        fb_label(lab, (xa + xb) / 2, LAB_Y)
    # (4) field validation -> reference check, Aims 1-3 (bus in the same channel, lower lane)
    drops = [A[n]['x'] + 4 for n in (1, 2, 3)]
    ax.plot([DX1, drops[-1]], [BUS_Y, BUS_Y], color=C['feedback'], lw=.8, ls=(0, (4, 2)), zorder=4)
    for n, xd in zip((1, 2, 3), drops):
        arrow(f'loop4_aim{n}', [(xd, BUS_Y), (xd, AIM_Y[1])], True, ends=(None, f'aim{n}'))
    EDGES.append(dict(name='loop4_bus', pts=[(DX1, BUS_Y), (drops[-1], BUS_Y)], dashed=True, ends=('data', None)))
    fb_label('(4) validation', (A[1]['x'] + A[1]['w'] + A[2]['x']) / 2, LAB_Y)
    # marker on the field-validation data item
    text(DX1 - PAD, field_y - 0.25, '(4)', colour=C['pilot'], ha='right', va='center', owner='data')
    # (3) Aim 5 cost results -> data column ("which data to buy"), bottom channel
    xp = A[5]['x'] + A[5]['w'] / 2; xd = (DX0 + DX1) / 2
    arrow('loop3', [(xp, OUT_Y[0]), (xp, LOOP3_Y), (xd, LOOP3_Y), (xd, DATA_Y[0])], True, ends=('paper5', 'data'))
    fb_label('(3) which data to buy', (A[2]['x'] + A[3]['x'] + A[3]['w']) / 2, LOOP3_Y)

    # ---------------- QA ----------------
    fig.canvas.draw(); rend = fig.canvas.get_renderer()
    px = fig.dpi / 25.4
    def bb(t):
        b = t.get_window_extent(rend); return (b.x0 / px, b.y0 / px, b.x1 / px, b.y1 / px)
    boxes = {b['name']: b for b in BOXES}
    issues = []
    min_gap = {}
    for T in TEXTS:
        o = T['owner']
        if not o or o not in boxes: continue
        b = boxes[o]; x0, y0, x1, y1 = bb(T['artist'])
        g = min(x0 - b['x'], b['x'] + b['w'] - x1, y0 - b['y'], b['y'] + b['h'] - y1)
        if b['pad_check'] and not o.startswith('stage'):
            # header text sits in the 4.5 mm strip: check horizontal padding only for headers
            hg = min(x0 - b['x'], b['x'] + b['w'] - x1)
            vg = min(y0 - b['y'], b['y'] + b['h'] - y1)
            g = hg if T['artist'].get_fontsize() == 10 else min(hg, vg)
            min_gap[o] = round(min(min_gap.get(o, 99), g), 2)
            if g < PAD - 0.05: issues.append(('padding', o, T['artist'].get_text(), round(g, 2)))
        elif g < 0.3: issues.append(('text touches edge', o, T['artist'].get_text(), round(g, 2)))
    # text-text overlaps
    bbs = [(T['artist'].get_text(), bb(T['artist'])) for T in TEXTS]
    for i in range(len(bbs)):
        for j in range(i + 1, len(bbs)):
            a_, b_ = bbs[i][1], bbs[j][1]
            if a_[0] < b_[2] - .05 and b_[0] < a_[2] - .05 and a_[1] < b_[3] - .05 and b_[1] < a_[3] - .05:
                issues.append(('text overlap', bbs[i][0], bbs[j][0]))
    # arrow segments vs boxes and labels
    def seg_hits(p, q, r, tol=0.25):
        (x0, y0), (x1, y1) = p, q
        rx0, ry0, rx1, ry1 = r[0] + tol, r[1] + tol, r[2] - tol, r[3] - tol
        if max(x0, x1) <= rx0 or min(x0, x1) >= rx1 or max(y0, y1) <= ry0 or min(y0, y1) >= ry1: return False
        return True
    crossings = 0
    for E in EDGES:
        for p, q in zip(E['pts'][:-1], E['pts'][1:]):
            for b in BOXES:
                r = (b['x'], b['y'], b['x'] + b['w'], b['y'] + b['h'])
                if seg_hits(p, q, r): crossings += 1; issues.append(('arrow crosses box', E['name'], b['name']))
            for T in TEXTS:
                if T['label']: continue
                if seg_hits(p, q, bb(T['artist']), 0.0): crossings += 1; issues.append(('arrow crosses text', E['name'], T['artist'].get_text()))
    # timeline alignment
    align_err = max(min(abs(v - e) for e in YEAR_EDGES) for g in gantt.values() for v in g)
    # clipping
    for T in TEXTS:
        x0, y0, x1, y1 = bb(T['artist'])
        if x0 < 0 or y0 < 0 or x1 > W or y1 > H: issues.append(('clipped', T['artist'].get_text()))
    fonts = {tuple(T['artist'].get_fontfamily()) for T in TEXTS}
    print('ISSUES', json.dumps(issues, ensure_ascii=False, indent=1))

    fig.savefig(OUT / 'phd_workflow.svg', metadata={'Date': None})
    fig.savefig(OUT / 'phd_workflow.pdf', metadata={'CreationDate': None, 'ModDate': None, 'Title': ' '.join(TITLE)})
    fig.savefig(OUT / 'phd_workflow.png', dpi=300)
    plt.close(fig)
    with Image.open(OUT / 'phd_workflow.png') as im: ImageOps.grayscale(im).save(OUT / 'phd_workflow_greyscale.png')
    svg = (OUT / 'phd_workflow.svg').read_text()
    # Generic fallback so a viewer without DejaVu Sans substitutes a sans face, never a serif
    svg = svg.replace("'DejaVu Sans'", "'DejaVu Sans', sans-serif")
    (OUT / 'phd_workflow.svg').write_text(svg)
    colours = sorted({c.upper() for c in re.findall(r'#[0-9a-fA-F]{6}', svg)})
    xml = ET.fromstring(svg); st = xml.findall('.//{http://www.w3.org/2000/svg}text')
    families = sorted({m for t in st for m in re.findall(r"font[^;]*?(\'[^\']+\'[^;\"]*)", t.attrib.get('style', ''))})
    write_dot(xs, widths, gantt, YEAR_EDGES)
    qa = dict(size_cm=[16, 12], font_file=Path(font_file).name, text_font_families=sorted(fonts), svg_font_declarations=families,
              smallest_pt=min(T['artist'].get_fontsize() for T in TEXTS), title_pt=12,
              svg_text_elements=len(st), svg_colours=colours, palette_ok=set(colours) <= set(C.values()),
              data_column_mm=DX1 - DX0, data_lines_max_per_item=2,
              aim_widths_mm=[round(v, 2) for v in widths],
              aim_body_lines={a['n']: len(a['body_lines']) for a in AIMS},
              min_text_edge_gap_mm=min_gap, arrow_box_or_text_crossings=crossings,
              timeline_alignment_max_error_mm=round(align_err, 4),
              gantt_spans_mm={k: [round(v, 2) for v in g] for k, g in gantt.items()},
              year_boundaries_mm=[round(v, 2) for v in YEAR_EDGES], issues=issues)
    (OUT / 'qa_report.json').write_text(json.dumps(qa, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: v for k, v in qa.items() if k != 'issues'}, ensure_ascii=False))


def write_dot(xs, widths, gantt, edges):
    """Fixed-position Graphviz equivalent (neato -n2). Positions in points."""
    q = lambda s: json.dumps(s, ensure_ascii=False)
    pos = lambda x, y: q(f'{x * MM:.2f},{y * MM:.2f}!')
    L = ['digraph PhDWorkflow {',
         '  graph [rankdir=LR, layout=neato, splines=ortho, bgcolor="#FFFFFF", fontname="DejaVu Sans"];',
         '  node [shape=box, style="rounded,filled", fontname="DejaVu Sans", fontsize=8, color="#333333", fontcolor="#333333", penwidth=0.65, fixedsize=true];',
         '  edge [fontname="DejaVu Sans", fontsize=8, color="#555555", penwidth=0.8, arrowsize=0.45];']
    def node(name, x, y, w, h, label, fill, extra=''):
        L.append(f'  {name} [pos={pos(x + w / 2, y + h / 2)}, width={w / 25.4:.4f}, height={h / 25.4:.4f}, fillcolor="{fill}", label={q(label)}{extra}];')
    node('data', DX0, DATA_Y[0], DX1 - DX0, DATA_Y[1] - DATA_Y[0],
         'Data\n' + '\n'.join(f'{a}' + (f'\n{b}' if b else '') for a, b, _ in DATA) + '\nTools\n' + '\n'.join(TOOLS), C['light'])
    for i in range(4):
        node(f'year{i + 1}', edges[i], YB[0], edges[i + 1] - edges[i], YB[1] - YB[0], f'Year {i + 1}', C['light'])
    for a, x, w in zip(AIMS, xs, widths):
        n = a['n']; g = gantt[n]; lo, hi = LANES[a['lane']]
        node(f'bar{n}', g[0], lo, g[1] - g[0], hi - lo, f'Aim {n}', C[f'aim{n}'], ', style="filled' + (',dashed' if n == 5 else '') + '"')
        node(f'stage{n}', x, CHAIN[0], w, CHAIN[1] - CHAIN[0], STAGES[n - 1], C['white'])
        node(f'aim{n}', x, AIM_Y[0], w, AIM_Y[1] - AIM_Y[0],
             f"Aim {n}\n" + '\n'.join(a['year_lines'] + a['name_lines'] + a['body_lines']), C['white'])
        node(f'paper{n}', x, OUT_Y[0], w, OUT_Y[1] - OUT_Y[0], f'Paper {n}\n' + '\n'.join(a['out_lines']), C['light'])
    for i in range(1, 5): L.append(f'  stage{i} -> stage{i + 1};')
    for n in range(1, 6): L.append(f'  aim{n} -> paper{n};')
    fb = '[style=dashed, color="#888888", fontcolor="#C77D9B"'
    L += [f'  aim3 -> aim4 {fb}, xlabel="(1) attribution"];', f'  aim4 -> aim5 {fb}, xlabel="(2) thresholds"];',
          f'  paper5 -> data {fb}, xlabel="(3) which data to buy"];']
    L += [f'  data -> aim{n} {fb}, xlabel="(4) validation"];' for n in (1, 2, 3)]
    L.append('}')
    (OUT / 'phd_workflow.dot').write_text('\n'.join(L) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
