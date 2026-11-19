#!/usr/bin/env python3
"""Build targeted-upgrade (hybrid) DSMs: 5 m everywhere, 0.5 m on priority blocks.

Rules are in config/hybrid_upgrade_config.json. Read-only inputs:
data/processed/pre_svf/dsm_{5m,0p5m}.tif and data/verification/observers_pre_svf.csv.
Writes data/processed/shade/hybrid_XXpct/{dsm,upgrade_mask}_hybrid_XXpct.tif (git-ignored)
and tables/hybrid_upgrade_summary.csv.

  .venv/bin/python scripts/make_hybrid_dsm.py            # build
  .venv/bin/python scripts/make_hybrid_dsm.py --selftest # synthetic checks only
"""
from __future__ import annotations
import argparse, csv, json, sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import rasterio

ROOT = Path(__file__).resolve().parents[1]
K = 10  # 5 m / 0.5 m


def upsample(z5, k=K):
    return np.kron(z5, np.ones((k, k)))


def block_priority(shape5, transform5, pts_xy):
    """Distance (m) from each 5 m block centre to the nearest point; order = argsort (stable)."""
    rr, cc = np.mgrid[0:shape5[0], 0:shape5[1]]
    xs, ys = transform5 * (cc + 0.5, rr + 0.5)
    d = np.full(shape5, np.inf)
    for x, y in pts_xy:
        d = np.minimum(d, np.hypot(np.asarray(xs) - x, np.asarray(ys) - y))
    order = np.argsort(d.ravel(), kind='stable')  # ties -> row-major (row, col)
    return d, order


def build(z05, z5, transform5, pts_xy, share):
    n_blocks = z5.size; n_up = int(round(share * n_blocks))
    d, order = block_priority(z5.shape, transform5, pts_xy)
    mask5 = np.zeros(z5.shape, bool); mask5.ravel()[order[:n_up]] = True
    mask05 = upsample(mask5.astype(np.uint8)).astype(bool)
    hyb = np.where(mask05, z05, upsample(z5))
    radius = float(d.ravel()[order[n_up - 1]]) if n_up else 0.0
    return hyb, mask05, dict(n_blocks_upgraded=n_up, n_blocks_total=n_blocks,
                             share_realised=n_up / n_blocks, max_block_centre_dist_m=radius)


def write(path, arr, profile, dtype):
    p = dict(profile); p.update(dtype=dtype, count=1, compress='LZW', tiled=True, blockxsize=256, blockysize=256)
    if dtype == 'uint8':
        p.update(nodata=None)
    with rasterio.open(path, 'w', **p) as dst:
        dst.write(arr.astype(dtype), 1)


def main_build(cfg):
    with rasterio.open(ROOT / cfg['reference_dsm']) as s:
        z05 = s.read(1).astype('float64'); prof05 = s.profile; t05 = s.transform
    with rasterio.open(ROOT / cfg['base_dsm']) as s:
        z5 = s.read(1).astype('float64'); t5 = s.transform
    assert z05.shape == (z5.shape[0] * K, z5.shape[1] * K) and (t05.c, t05.f) == (t5.c, t5.f)
    pts = [p for p in csv.DictReader(open(ROOT / 'data/verification/observers_pre_svf.csv')) if p['point_id'].startswith('B_')]
    assert len(pts) == 15
    xy = [(float(p['x']), float(p['y'])) for p in pts]
    rows = []
    area_km2 = z5.size * t5.a * t5.a / 1e6
    for share in cfg['target_shares']:
        tag = cfg['tags'][f'{share:g}' if share else '0.0']
        out = ROOT / cfg['output_dir'].format(tag=tag); out.mkdir(parents=True, exist_ok=True)
        hyb, m05, info = build(z05, z5, t5, xy, share)
        write(out / cfg['dsm_name'].format(tag=tag), hyb, prof05, 'float64')
        write(out / cfg['mask_name'].format(tag=tag), m05, prof05, 'uint8')
        with rasterio.open(out / cfg['dsm_name'].format(tag=tag)) as s:
            back = s.read(1); assert np.array_equal(back, hyb) and s.transform == t05
        # buried flags on the hybrid surface (src/pre_svf.observers rule)
        nb = 0
        for p in pts:
            r, c = rasterio.transform.rowcol(t05, float(p['x']), float(p['y']))
            nb += hyb[r, c] > float(p['z_obs'])
        rows.append(dict(tag=tag, target_share=share, **info,
                         upgraded_area_km2=info['n_blocks_upgraded'] * t5.a * t5.a / 1e6,
                         domain_area_km2=area_km2, n_points_buried=int(nb),
                         dsm_rmse_vs_ref_m=float(np.sqrt(np.mean((hyb - z05) ** 2)))))
        print(f"{tag}: {info['n_blocks_upgraded']} blocks ({100*info['share_realised']:.2f}%), "
              f"{rows[-1]['upgraded_area_km2']:.4f} km2, buffer ~{info['max_block_centre_dist_m']:.1f} m, "
              f"buried {nb}/15, DSM RMSE {rows[-1]['dsm_rmse_vs_ref_m']:.3f} m")
    with open(ROOT / 'tables/hybrid_upgrade_summary.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def selftest():
    from rasterio.transform import from_origin
    z5 = np.arange(16, dtype=float).reshape(4, 4); z05 = upsample(z5) + 100  # reference distinct
    t5 = from_origin(0, 20, 5, 5)
    h0, m0, i0 = build(z05, z5, t5, [(2.5, 17.5)], 0.0)
    assert not m0.any() and np.array_equal(h0, upsample(z5)), '0% = pure upsampled 5 m'
    h1, m1, i1 = build(z05, z5, t5, [(2.5, 17.5)], 1.0)
    assert m1.all() and np.array_equal(h1, z05), '100% = reference'
    h, m, i = build(z05, z5, t5, [(2.5, 17.5)], 0.25)
    assert i['n_blocks_upgraded'] == 4 and m[:10, :10].all(), 'nearest block first'
    assert np.array_equal(h[m], z05[m]) and np.array_equal(h[~m], upsample(z5)[~m])
    assert m.sum() == 4 * K * K and m.reshape(4, K, 4, K).all(axis=(1, 3)).sum() == 4, 'whole blocks only'
    print('SELFTEST make_hybrid_dsm PASS')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--selftest', action='store_true'); a = ap.parse_args()
    cfg = json.loads((ROOT / 'config/hybrid_upgrade_config.json').read_text())
    selftest() if a.selftest else main_build(cfg)
