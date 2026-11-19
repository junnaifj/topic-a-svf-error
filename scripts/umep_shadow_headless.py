#!/usr/bin/env python3
"""Headless re-execution of UMEP 'Daily Shadow Pattern' (no QGIS import).

Same approach as src/umep_core.py: the UNCHANGED function definitions are parsed
out of the installed processing_umep plugin with `ast` and executed in a private
namespace (dailyshading, day_of_year, dectime_to_timevec from
functions/dailyshading.py; shadowingfunctionglobalradiation from
util/shadowingfunctions.py; every function of
util/SEBESOLWEIGCommonFiles/sun_position.py). Only the GUI wrapper
(processor/shadow_generator_algorithm.py) is re-implemented, line for line:
  dsm nodata -> 0, shift if min < 0, scale = 1/pixel size,
  lon/lat = WGS84 of the raster's lower-left corner (minx, miny),
  no vegetation, no wall shadows, onetime = 0, DST = 0.
UMEP's saveraster (GDAL float32, nodata -9999, same geotransform/CRS) is
replaced by an equivalent rasterio writer.

Validation (`--validate`): re-runs the existing GUI inputs and requires
bit-identical Shadow_*_LST.tif rasters vs data/processed/shade/{tag}/.
Only if that passes may the hybrid DSMs be run headlessly.

Usage:
  .venv/bin/python scripts/umep_shadow_headless.py --dsm IN.tif --out DIR --date 2026-06-21
  .venv/bin/python scripts/umep_shadow_headless.py --validate 5m [--date 2026-06-21]
"""
from __future__ import annotations
import argparse, ast, datetime as dt, hashlib, json, sys, tempfile, shutil, time
from pathlib import Path
from types import SimpleNamespace
sys.dont_write_bytecode = True
import numpy as np
import rasterio
from rasterio.warp import transform as warp_transform

ROOT = Path(__file__).resolve().parents[1]


def find_plugin():
    base = Path.home() / 'Library/Application Support/QGIS'
    paths = sorted(base.glob('QGIS*/profiles/*/python/plugins/processing_umep'))
    assert len(paths) == 1, f'Select one installed plugin explicitly: {paths}'
    return paths[0]


def extract(path, names, ns):
    text = path.read_text(); tree = ast.parse(text, filename=str(path))
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and (names is None or n.name in names)]
    if names is not None:
        assert {n.name for n in nodes} == set(names), (path, names)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), 'exec'), ns)
    return {n.name: hashlib.sha256(ast.get_source_segment(text, n).encode()).hexdigest() for n in nodes}


class Feedback:
    def isCanceled(self): return False
    def setProgress(self, *_): pass
    def setProgressText(self, *_): pass


def load_umep():
    plug = find_plugin(); hashes = {}
    sp_ns = {'np': np, 'datetime': dt}
    hashes.update(extract(plug / 'util/SEBESOLWEIGCommonFiles/sun_position.py', None, sp_ns))
    sh_ns = {'np': np, 'radians': __import__('math').radians}
    hashes.update(extract(plug / 'util/shadowingfunctions.py', ['shadowingfunctionglobalradiation'], sh_ns))
    ds_ns = {'np': np, 'dt': dt, 'range': range,
             'shadow': SimpleNamespace(shadowingfunctionglobalradiation=sh_ns['shadowingfunctionglobalradiation']),
             'sp': SimpleNamespace(sun_position=sp_ns['sun_position'])}
    hashes.update(extract(plug / 'functions/dailyshading.py', ['dailyshading', 'day_of_year', 'dectime_to_timevec'], ds_ns))
    meta = {'plugin': str(plug), 'version': next((l.split('=', 1)[1].strip() for l in (plug / 'metadata.txt').read_text().splitlines()
                                                   if l.startswith('version=')), '?'), 'function_sha256': hashes}
    return ds_ns, meta


def run(dsm_path, out_dir, date, utc=8, interval=30.0):
    ds_ns, meta = load_umep()
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    with rasterio.open(dsm_path) as src:
        dsm = src.read(1).astype(float); nd = src.nodata; prof = src.profile
        tr = src.transform; w, h = src.width, src.height; crs = src.crs
    if nd is not None:
        dsm[dsm == nd] = 0.
    if dsm.min() < 0:
        dsm = dsm + np.abs(dsm.min())
    minx = tr.c; miny = tr.f + w * tr.d + h * tr.e
    lons, lats = warp_transform(crs, 'EPSG:4326', [minx], [miny])
    lon, lat = lons[0], lats[0]
    scale = 1 / tr.a
    out_prof = dict(driver='GTiff', dtype='float32', nodata=-9999.0, width=w, height=h, count=1,
                    crs=crs, transform=tr)

    def saveraster(_gdal_data, filename, raster):
        with rasterio.open(filename, 'w', **out_prof) as dst:
            dst.write(np.asarray(raster, dtype='float32'), 1)
    ds_ns['saveraster'] = saveraster
    d = dt.datetime.strptime(date, '%Y-%m-%d')
    tv = [d.year, d.month, d.day, 0, 0, 0]
    t0 = time.time()
    res = ds_ns['dailyshading'](dsm, 0, 0, scale, lon, lat, dsm.shape[0], dsm.shape[1], tv, utc, 0,
                                interval, 0, Feedback(), str(out_dir), None, 0.0, 0, 0, 0, 0)
    saveraster(None, str(out_dir / f"shadow_fraction_on_{d:%Y%m%d}.tif"), res['shfinal'])
    meta.update(dsm=str(dsm_path), lon=lon, lat=lat, scale=scale, date=date, utc=utc, interval_min=interval,
                seconds=round(time.time() - t0, 1), generated=dt.datetime.now().isoformat(timespec='seconds'))
    (out_dir / 'headless_run_meta.json').write_text(json.dumps(meta, indent=2) + '\n')
    return meta


def compare(ref_dir, new_dir, date):
    day = date.replace('-', ''); out = []
    refs = sorted(Path(ref_dir).glob(f'Shadow_{day}_*_LST.tif'))
    for r in refs:
        n = Path(new_dir) / r.name
        if not n.exists():
            out.append((r.name, 'missing', None)); continue
        with rasterio.open(r) as a, rasterio.open(n) as b:
            A, B = a.read(1), b.read(1)
            same_geo = a.transform == b.transform and a.shape == b.shape
        ndiff = int(np.sum(A != B)) if A.shape == B.shape else -1
        out.append((r.name, 'identical' if ndiff == 0 and same_geo else 'DIFFERENT', ndiff))
    extra = {p.name for p in Path(new_dir).glob(f'Shadow_{day}_*_LST.tif')} - {r.name for r in refs}
    return out, sorted(extra)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--dsm'); ap.add_argument('--out'); ap.add_argument('--date', default='2026-06-21')
    ap.add_argument('--validate', help='resolution tag (0p5m/1m/5m/30m): re-run GUI input, compare bitwise')
    ap.add_argument('--shade-root', default='data/processed/shade')
    a = ap.parse_args()
    if a.validate:
        tmp = Path(tempfile.mkdtemp(prefix=f'umep_headless_{a.validate}_'))
        try:
            meta = run(ROOT / f'data/processed/pre_svf/dsm_{a.validate}.tif', tmp, a.date)
            res, extra = compare(ROOT / a.shade_root / a.validate, tmp, a.date)
        finally:
            shutil.rmtree(tmp)
        bad = [x for x in res if x[1] != 'identical']
        print(json.dumps({'tag': a.validate, 'date': a.date, 'lon': meta['lon'], 'lat': meta['lat'],
                          'n_ref_steps': len(res), 'n_identical': len(res) - len(bad), 'not_identical': bad,
                          'extra_steps': extra, 'seconds': meta['seconds']}, indent=1))
        sys.exit(0 if res and not bad and not extra else 1)
    print(json.dumps(run(a.dsm, a.out, a.date), indent=1))


if __name__ == '__main__':
    main()
