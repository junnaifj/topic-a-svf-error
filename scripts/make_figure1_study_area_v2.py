#!/usr/bin/env python3
"""Figure 1 (a-c) v2: assemble panels from the existing context maps.

Run from the repository root:  .venv/bin/python scripts/make_figure1_study_area_v2.py
Inputs (read-only, local previews rendered at 300 dpi by make_context_maps.py and
make_mongkok_checkpoint_map.py): materials_local/previews/M1_locator.png,
M5_mongkok_boundary_checkpoints.png (left panel only), M3_checkpoints.png.
Pixels are cropped, not re-plotted, so coordinates, grey hillshade and the
atlas class colours (make_context_maps.PALETTE) are unchanged.
Outputs: figures/figure1{a,b,c}_*_v2.png (300 dpi) + .pdf.
"""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1] if len(sys.argv) < 2 else Path(sys.argv[1])
SRC = ROOT/'materials_local/previews'
OUT = ROOT/'figures'
PALETTE = {'A_low': '#7A9CC6', 'A_roof': '#C98A7A', 'A_edge': '#D2B26E',
           'B_open': '#8DB596', 'B_narrow': '#9C8DC1', 'B_contrast': '#C77D9B'}  # = make_context_maps.PALETTE
import matplotlib  # DejaVu Sans bundled with matplotlib, matching the maps' font
_TTF = Path(matplotlib.get_data_path())/'fonts/ttf'
FONT, FONT_R = str(_TTF/'DejaVuSans-Bold.ttf'), str(_TTF/'DejaVuSans.ttf')


def font(bold, size):
    for p in ([FONT] if bold else [FONT_R]) + ['/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % ('-Bold' if bold else '')]:
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default()


def header(img, text, pad=40, h=110):
    out = Image.new('RGB', (img.width, img.height + h), 'white')
    out.paste(img, (0, h))
    ImageDraw.Draw(out).text((pad, 25), text, fill='#222222', font=font(True, 54))
    return out


def save(img, name):
    img.save(OUT/(name+'.png'), dpi=(300, 300))
    img.save(OUT/(name+'.pdf'), resolution=300)
    print(OUT/(name+'.png'), img.size)


def main():
    m1 = Image.open(SRC/'M1_locator.png').convert('RGB')
    m3 = Image.open(SRC/'M3_checkpoints.png').convert('RGB')
    m5 = Image.open(SRC/'M5_mongkok_boundary_checkpoints.png').convert('RGB')
    assert m1.size == (3600, 2100) and m3.size == (3600, 2700) and m5.size == (4200, 2550)

    # (a) M1, both panels + its own source note; drop the "M1 |" suptitle.
    top, note = m1.crop((0, 290, 3600, 1750)), m1.crop((0, 1935, 3600, 2065))  # close the empty band
    body = Image.new('RGB', (3600, top.height + note.height + 20), 'white')
    body.paste(top, (0, 0)); body.paste(note, (0, top.height + 20))
    a = header(body, '(a) Mong Kok in the Pearl River Delta', pad=200)
    save(a, 'figure1a_prd_locator_v2')

    # (b) M5 left panel only (planning boundary + core + checkpoints); drop its title.
    b = m5.crop((20, 490, 1840, 1895))
    leg_h, note_h = 150, 120
    canvas = Image.new('RGB', (b.width, b.height + leg_h + note_h), 'white')
    canvas.paste(b, (0, 0))
    d = ImageDraw.Draw(canvas); f = font(False, 34); x = 150; y0 = b.height + 25
    for i, (k, c) in enumerate(PALETTE.items()):
        cx = x + (i % 3)*560; cy = y0 + (i//3)*58 + 18; r = 15
        if k.startswith('A'):
            d.polygon([(cx, cy-r), (cx-r, cy+r), (cx+r, cy+r)], fill=c, outline='#333333')
        else:
            d.ellipse([cx-r, cy-r+3, cx+r, cy+r+3], fill=c, outline='#333333')
        d.text((cx+28, cy-17), f'{k} (5)', fill='#222222', font=f)
    d.text((150, b.height + leg_h), 'Boundary: Town Planning Board OZP S/K3/38 (CSDI / DATA.GOV.HK). Hillshade: CEDD 2020\n'
           'LiDAR DSM. Dashed: pilot core. EPSG:2326. Colours as checkpoint atlas.', fill='#555555', font=font(False, 30), spacing=8)
    save(header(canvas, '(b) Mong Kok planning scheme and study core', pad=150), 'figure1b_ozp_core_v2')

    # (c) M3 full labelled map + legend + note; drop the "M3 |" title, trim side margins.
    c = header(m3.crop((150, 280, 3280, 2660)), '(c) Thirty frozen A/B checkpoints', pad=400)
    save(c, 'figure1c_checkpoints_v2')


if __name__ == '__main__':
    main()
