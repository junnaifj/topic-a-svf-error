#!/usr/bin/env python3
"""Figure 2 (RP Skeleton v1). Title, note and source sit in the RP caption, not in the image.
Grey dashed line = cost data to Aim 4; pink line = six error sources varied under control.
: research design and workflow, vertical top-down flowchart.
Content from Notion 'RP Skeleton v1' (Aims/RQs, 5.1-5.5, 7.2) only; no pilot numbers.
Style follows scripts/make_figure2_pilot_v1.py (DejaVu Sans, 0.65 pt edges, palette)."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle

STYLE = {'font.family': 'DejaVu Sans', 'font.size': 8, 'pdf.fonttype': 42, 'svg.fonttype': 'none',
         'mathtext.fontset': 'dejavusans', 'savefig.facecolor': 'white'}
plt.rcParams.update(STYLE)
A1, A2, A3, A4, ACC = '#7A9CC6', '#C98A7A', '#D2B26E', '#8DB596', '#C77D9B'
DARK, ARROW, GREY, LIGHT, NOTE = '#333333', '#555555', '#888888', '#F2F2F2', '#555555'

W_CM, H_CM = 16, 23.1
fig = plt.figure(figsize=(W_CM / 2.54, H_CM / 2.54))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 160); ax.set_ylim(0, 231); ax.axis('off')

def box(x, y, w, h, text=None, fc='white', ec=DARK, lw=.65, fs=8, bold=False, ha='center', ls='-', r=1.6, tc=DARK):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0,rounding_size={r}', fc=fc, ec=ec, lw=lw, ls=ls, zorder=2))
    if text:
        tx = x + w / 2 if ha == 'center' else x + 2.2
        ax.text(tx, y + h / 2, text, ha=ha, va='center', fontsize=fs, color=tc, fontweight='bold' if bold else 'normal', linespacing=1.25, zorder=3)

def tabbox(x, y, w, h, tab, col, cols):
    box(x, y, w, h)
    tw = min(len(tab) * 1.6 + 6, w - 6)
    ax.add_patch(FancyBboxPatch((x + (w - tw) / 2, y + h - 2.6), tw, 5.2, boxstyle='round,pad=0,rounding_size=1.2', fc=col, ec=DARK, lw=.65, zorder=4))
    ax.text(x + w / 2, y + h, tab, ha='center', va='center', fontsize=8, fontweight='bold', color='white', zorder=5)
    n = 1
    for k, lines in enumerate(cols):
        txt = []
        for l in lines:
            parts = l.split('|')
            txt.append(f'{n}. {parts[0]}' + ''.join('\n    ' + p for p in parts[1:])); n += 1
        ax.text(x + 2.2 + k * w * 0.46, y + h - 4.6, '\n'.join(txt), ha='left', va='top', fontsize=8, color=DARK, linespacing=1.28, zorder=3)

def group(x, y, w, h, title, col, tx=None):
    ax.add_patch(Rectangle((x, y), w, h, fill=False, ec=col, lw=1.0, ls=(0, (4, 2)), zorder=1))
    if title:
        ax.text(x + w / 2 if tx is None else tx, y + h + 1.6, title, ha='center', va='bottom', fontsize=9, fontweight='bold', color=DARK)

def arrow(p, q, col=ARROW, lw=.8, ls='-'):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle='-|>', mutation_scale=7, color=col, lw=lw, ls=ls, zorder=1.5, shrinkA=0, shrinkB=0))

def line(xs, ys, col=ARROW, lw=.8, ls='-'):
    ax.plot(xs, ys, color=col, lw=lw, ls=ls, zorder=1.5, solid_capstyle='butt')


# ---------------- Inputs ----------------
LX, LW = 3, 55
specs = [
    ('Data: Hong Kong', A1, [['CEDD 2020 0.5 m LiDAR|DSM/DTM (reference)', 'LandsD 3D models|(LoD1/LoD2)']], 225, 20),
    ('Data: Singapore', A2, [['SLA airborne LiDAR|(data-sharing via NUS)', 'SLA 3D city model;|HDB 3D (open fallback)']], 199, 20),
    ('Cheap / global morphology', A3, [['Building footprints', 'GHSL and WSF 3D heights', 'Local Climate Zones', 'Copernicus GLO-30 DEM']], 173, 22),
    ('Forcing, field and cost', A4, [['HKO / Singapore hourly|meteorological forcing', 'Field: Tmrt (ISO 7726),|fisheye SVF, RTK heights', 'Cost: LegCo papers, CEDD|contracts, SLA tenders,|own run logs']], 145, 33),
    ('Six error sources', ACC, [['Resolution', 'Vertical error', 'Representation', 'Observer definition', 'Computation grid', 'Tree-canopy representation']], 106, 31),
]
mids = []
for tab, col, cols, top, h in specs:
    tabbox(LX, top - h, LW, h, tab, col, cols); mids.append(top - h / 2)
ES_LX, ES_W = LX, LW

# ---------------- Diagnosis ----------------
GX, GW, GY0, GY1 = 66, 91, 116, 222
group(GX, GY0, GW, GY1 - GY0, 'Diagnosis (Aims 1–3)', '#2F4F6F')
cy, ch, cw = 203, 11, 18
gap = (GW - 8 - 4 * cw) / 3
cxs = [GX + 4 + i * (cw + gap) for i in range(4)]
for cx, lab in zip(cxs, ['DSM', 'SVF /\nshade', 'Tmrt\n(SOLWEIG)', 'UTCI']):
    box(cx, cy, cw, ch, lab, fc=LIGHT)
for i in range(3):
    arrow((cxs[i] + cw, cy + ch / 2), (cxs[i + 1], cy + ch / 2))
ax.text(GX + GW / 2, cy + ch + 1.6, 'Physical modelling chain, same for every degraded surface', ha='center', va='bottom', fontsize=7.6, color=NOTE, style='italic')

def aimbox(x, y, w, h, n, col, title, rq, body, ha='left'):
    box(x, y, w, h)
    ax.add_patch(FancyBboxPatch((x, y + h - 5.4), w, 5.4, boxstyle='round,pad=0,rounding_size=1.6', fc=col, ec=DARK, lw=.65, zorder=3))
    tx = x + 2.2 if ha == 'left' else x + w / 2
    ax.text(tx, y + h - 2.7, f'Aim {n}  {title}', ha=ha, va='center', fontsize=8.3, fontweight='bold', color='white', zorder=4)
    ax.text(tx, y + h - 7.0, rq, ha=ha, va='top', fontsize=7.6, style='italic', color=DARK, zorder=4)
    ax.text(tx, y + h - 11.6, body, ha=ha, va='top', fontsize=7.8, color=DARK, linespacing=1.3, zorder=4)

AX, AW, AH = GX + 4, GW - 8, 22
ay = [175, 149, 122]
aimbox(AX, ay[0], AW, AH, 1, A1, 'Thresholds and morphology', 'RQ1: How fine must 3D data be for stable decisions?',
       'Controlled degradation, 0.5–30 m (block mean)\nMorphology predictor; leave-one-city-out')
aimbox(AX, ay[1], AW, AH, 2, A2, 'Vertical error, representation, observer', 'RQ2: What do observers fix, and what only better data?',
       'Monte Carlo vertical error (±0.5, 1, 3, 5 m)\nRaster vs LoD1 vs LoD2; observer relocation')
aimbox(AX, ay[2], AW, AH, 3, A3, 'Propagation and attribution', 'RQ3: Which sources dominate Tmrt / UTCI decisions?',
       'Factorial design; Sobol $S_i$, $S_{Ti}$ (Saltelli sampling)\nCanopy scenario (Year 3); field validation')
xm = GX + GW / 2
arrow((xm, cy), (xm, ay[0] + AH)); arrow((xm, ay[0]), (xm, ay[1] + AH)); arrow((xm, ay[1]), (xm, ay[2] + AH))

# inputs -> diagnosis via bus
BUS = 60.5
for yy in mids[:4]:
    line([LX + LW, BUS], [yy, yy])
line([BUS, BUS], [mids[3], mids[0]])
arrow((BUS, mids[0]), (GX, mids[0]))
# error sources -> diagnosis (accent)
ES = 63.2
line([LX + LW, ES], [mids[4], mids[4]], col=ACC, lw=.9)
line([ES, ES], [mids[4], ay[1] + AH / 2], col=ACC, lw=.9)
arrow((ES, ay[1] + AH / 2), (AX, ay[1] + AH / 2), col=ACC, lw=.9)
ax.text(ES - 0.8, mids[4] + 20, 'varied under control', rotation=90, ha='right', va='top', fontsize=7.4, color=ACC, linespacing=1.15)
# field data -> Aim 3 validation (dashed feedback)

# ---------------- Decision analysis ----------------
DX, DW, DY, DH = 66, 91, 82, 24
group(DX, DY, DW, DH, 'Decision analysis', '#8A4E45', tx=DX + 20)
bw = 39.5
box(DX + 4, DY + 4, bw, DH - 8, 'Decisions\nstreet ranking · top-k siting\nheat-stress class', fs=7.8)
box(DX + DW - 4 - bw, DY + 4, bw, DH - 8, 'Decision metrics\nSpearman ρ · top-k overlap\nregret (decision loss)', fs=7.8, fc=LIGHT)
arrow((DX + 4 + bw, DY + DH / 2), (DX + DW - 4 - bw, DY + DH / 2))
arrow((xm, GY0), (xm, DY + DH + 5.2))

# ---------------- Aim 4 synthesis ----------------
SX, SY, SW, SH = 8, 46, 149, 26
aimbox(SX, SY, SW, SH, 4, A4, 'Value of information and allocation',
       'RQ4: Does morphology-based placement reduce regret more cheaply than blanket or random upgrading?',
       'Cost vs decision-quality frontier for four strategies: all coarse · all fine ·\nmorphology-placed fine data · coarse data with corrected observers\nBudgeted allocation rule vs random and region-matched baselines; transfer to a new city',
       ha='center')
arrow((xm, DY), (xm, SY + SH))
# cost data -> Aim 4 (dashed, left margin)
line([LX, 1.2, 1.2], [mids[3] - 9, mids[3] - 9, SY + SH / 2], col=GREY, ls=(0, (4, 2)))
arrow((1.2, SY + SH / 2), (SX, SY + SH / 2), col=GREY)

# ---------------- Outputs ----------------
OY, OH = 3, 26
group(3, OY, 154, OH, '', '#8A4E45')
ax.text(5, OY + OH - 1.2, 'Outputs', ha='left', va='top', fontsize=9, fontweight='bold', color=DARK)
ow = 47; oxs = [6.5, 56.5, 106.5]
outs = ['Papers 1–4\nthresholds · error sources ·\nattribution · value of information',
        'Budgeted allocation rule and\nfitness-for-use map (where\nexisting data suffice)',
        'Open tool and code;\nopen Tmrt and fisheye SVF\nvalidation dataset']
for ox, t in zip(oxs, outs):
    box(ox, OY + 3, ow, OH - 10, t, fs=7.8)
line([xm, xm], [SY, 36]); line([oxs[0] + ow / 2, oxs[2] + ow / 2], [36, 36])
for ox in oxs:
    arrow((ox + ow / 2, 36), (ox + ow / 2, OY + OH - 7))

out = Path(__file__).resolve().parent
for ext in ('svg', 'pdf'):
    fig.savefig(out / f'phd_workflow_v2.{ext}')
fig.savefig(out / 'phd_workflow_v2.png', dpi=300)
print('saved', out)
