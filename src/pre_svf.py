"""Shared-domain preparation; no SVF calculation or observer adjustment."""
from pathlib import Path
import ast
import csv
import hashlib
import inspect
import json
import math
import numpy as np
import rasterio
from rasterio.transform import Affine, rowcol, xy
from rasterio.windows import Window, from_bounds
from .p5_block_mean import block_mean

RESOLUTIONS = (0.5, 1, 5, 30)


def sha256_file(path):
    result = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for chunk in iter(lambda: handle.read(1048576), b''):
            result.update(chunk)
    return result.hexdigest()


def p5_contract(root):
    notebook = json.loads((root / 'notebooks/01_dem_resample_compare.ipynb').read_text())
    definitions = []
    for cell in notebook['cells']:
        if cell['cell_type'] != 'code':
            continue
        source = ''.join(cell['source'])
        for node in ast.parse(source).body:
            if isinstance(node, ast.FunctionDef) and node.name == 'block_mean':
                definitions.append(ast.get_source_segment(source, node))
    assert len(definitions) == 1
    original = definitions[0]
    assert inspect.getsource(block_mean).strip() == original.strip(), 'P5 function differs'
    metrics = None
    for cell in notebook['cells']:
        for output in cell.get('outputs', []):
            text = ''.join(output.get('text', []))
            if text.startswith('Full-core metrics on original 0.5 m support:'):
                metrics = json.loads(text[text.index('['):])
    assert metrics is not None, 'Saved P5 metrics missing'
    return {'function_sha256': hashlib.sha256(original.encode()).hexdigest(),
            'notebook_sha256': sha256_file(root / 'notebooks/01_dem_resample_compare.ipynb'),
            'saved_metrics': metrics}


def aligned_domain(core_bounds, buffer_m):
    west, south, east, north = core_bounds
    width = math.ceil((east - west + 2 * buffer_m) / 30) * 30
    height = math.ceil((north - south + 2 * buffer_m) / 30) * 30
    x0, y0 = west - buffer_m, north + buffer_m
    return [x0, y0 - height, x0 + width, y0], width, height


def domain_spec(root, buffer_m=240):
    paths = [root / f'data/processed/cedd2020_{layer}_mosaic_0p5m.tif'
             for layer in ('dsm', 'dtm')]
    with rasterio.Env(GDAL_PAM_ENABLED='NO'), rasterio.open(root / 'data/processed/cedd2020_dsm_core_0p5m.tif') as core:
        cb = tuple(core.bounds)
        assert core.crs.to_epsg() == 2326 and core.res == (0.5, 0.5)
        assert (core.transform.c, core.transform.f) == (835257.5, 820282.5)
    available = []
    for path in paths:
        with rasterio.Env(GDAL_PAM_ENABLED='NO'), rasterio.open(path) as dataset:
            assert dataset.crs.to_epsg() == 2326 and dataset.res == (0.5, 0.5)
            available.append(tuple(dataset.bounds))
    def fits(bounds):
        return all(b[0] <= bounds[0] and b[1] <= bounds[1]
                   and b[2] >= bounds[2] and b[3] >= bounds[3] for b in available)
    bounds, width, height = aligned_domain(cb, buffer_m)
    possible = [b for b in range(0, int(min(min(cb[0]-a[0], cb[1]-a[1], a[2]-cb[2], a[3]-cb[3]) for a in available))+1, 30)
                if fits(aligned_domain(cb, b)[0])]
    if not fits(bounds):
        raise ValueError(f'Requested domain exceeds mosaic; largest buffer preserving all grid phases: {max(possible, default=None)} m. Stop.')
    return {'crs': 'EPSG:2326', 'bounds_order': ['west', 'south', 'east', 'north'],
            'bounds': bounds, 'size_m': {'width': width, 'height': height},
            'origin_convention': 'upper-left pixel edge; east-positive x, north-positive y',
            'origin': [bounds[0], bounds[3]], 'core_origin': [cb[0], cb[3]],
            'core_bounds': list(cb), 'requested_buffer_m': buffer_m,
            'realised_buffers_m': {'west': cb[0]-bounds[0], 'north': bounds[3]-cb[3],
                                   'east': bounds[2]-cb[2], 'south': cb[1]-bounds[1]},
            'rounding': 'Hold west/north edges fixed; round width/height upwards to multiples of 30 m',
            'resolutions_m': list(RESOLUTIONS), 'mosaic_bounds': available,
            'largest_fitting_buffer_on_30m_phase_m': max(possible)}


def read_domain(path, bounds):
    with rasterio.Env(GDAL_PAM_ENABLED='NO'), rasterio.open(path) as src:
        window = from_bounds(*bounds, transform=src.transform)
        components = np.array([window.col_off, window.row_off, window.width, window.height])
        assert np.allclose(components, np.round(components), atol=1e-10, rtol=0), 'Non-integer source window'
        window = Window(*np.round(components).astype(int))
        z = src.read(1, window=window, masked=True).astype('float64').filled(np.nan)
        transform = src.window_transform(window)
        return z, transform


def raster_name(layer, resolution):
    token = '0p5' if resolution == 0.5 else str(int(resolution))
    return f'{layer}_{token}m.tif'


def write_raster(path, array, transform):
    with rasterio.Env(GDAL_PAM_ENABLED='NO'), rasterio.open(
            path, 'w', driver='GTiff', height=array.shape[0], width=array.shape[1],
            count=1, dtype='float64', crs='EPSG:2326', transform=transform,
            nodata=-9999.0, compress='LZW', tiled=True, blockxsize=256, blockysize=256) as dst:
        dst.write(np.where(np.isfinite(array), array, -9999.0), 1)


def prepare_rasters(root, spec):
    output = root / 'data/processed/pre_svf'
    output.mkdir(parents=True, exist_ok=True)
    arrays = {}
    metadata = []
    for layer in ('dsm', 'dtm'):
        z, transform = read_domain(root / f'data/processed/cedd2020_{layer}_mosaic_0p5m.tif', spec['bounds'])
        assert (transform.c, transform.f) == tuple(spec['origin'])
        for resolution in (RESOLUTIONS if layer == 'dsm' else (0.5,)):
            result = block_mean(z, transform, resolution)
            tr = result['transform']
            offsets = [(spec['core_origin'][0]-tr.c) % resolution,
                       (tr.f-spec['core_origin'][1]) % resolution]
            assert offsets == [0.0, 0.0], 'Core origin does not fall on pixel edges'
            assert result['z'].shape == (int(spec['size_m']['height']/resolution), int(spec['size_m']['width']/resolution))
            path = output / raster_name(layer, resolution)
            write_raster(path, result['z'], tr)
            bad = np.argwhere(~np.isfinite(result['z']))
            missing = []
            for row, col in bad:
                x, y = xy(tr, int(row), int(col))
                missing.append({'row': int(row), 'col': int(col), 'x': x, 'y': y})
            if missing:
                (output / (path.stem+'_missing.json')).write_text(json.dumps(missing, indent=2))
            with rasterio.Env(GDAL_PAM_ENABLED='NO'), rasterio.open(path) as saved:
                values = saved.read(1, masked=True).filled(np.nan)
                np.testing.assert_array_equal(values, result['z'])
                assert saved.crs.to_epsg() == 2326 and list(saved.bounds) == spec['bounds']
                assert saved.transform == tr and saved.nodata == -9999
            metadata.append({'layer': layer, 'res_m': resolution,
                             'shape': list(result['z'].shape), 'edge_offsets_m': offsets,
                             'non_finite_pixels': len(bad), 'bytes': path.stat().st_size,
                             'sha256': sha256_file(path)})
            if layer == 'dsm':
                arrays[resolution] = result
    (output / 'domain_spec.json').write_text(json.dumps(spec, indent=2)+'\n')
    (root / 'config/domain_spec.json').write_text(json.dumps(spec, indent=2)+'\n')
    return arrays, metadata


def compare_core(root, arrays, contract):
    with rasterio.Env(GDAL_PAM_ENABLED='NO'), rasterio.open(root / 'data/processed/cedd2020_dsm_core_0p5m.tif') as src:
        native = src.read(1, masked=True).astype('float64').filled(np.nan)
        core_transform = src.transform
    outer = arrays[0.5]
    row, col = rowcol(outer['transform'], core_transform.c, core_transform.f)
    np.testing.assert_array_equal(outer['z'][row:row+native.shape[0], col:col+native.shape[1]], native)
    results = []
    for resolution in (1, 5, 30):
        original = block_mean(native, core_transform, resolution)
        k = original['k']
        p5 = np.repeat(np.repeat(original['z'], k, axis=0), k, axis=1)[:native.shape[0], :native.shape[1]]
        recalculated = float(np.sqrt(np.nanmean((p5-native)**2)))
        saved = next(m['rmse_m'] for m in contract['saved_metrics'] if m['res_m'] == resolution)
        assert abs(recalculated-saved) < 1e-12, 'P5 original support is not reproduced'
        scenario = arrays[resolution]
        reconstructed = np.repeat(np.repeat(scenario['z'], k, axis=0), k, axis=1)
        clipped = reconstructed[row:row+native.shape[0], col:col+native.shape[1]]
        delta = clipped-native
        valid = np.isfinite(delta)
        rmse = float(np.sqrt(np.mean(delta[valid]**2)))
        changed = ~np.isclose(clipped, p5, rtol=0, atol=1e-10, equal_nan=True)
        rr, cc = np.indices(native.shape)
        boundary = (rr >= native.shape[0]//k*k) | (cc >= native.shape[1]//k*k)
        assert not np.any(changed & ~boundary), 'An interior block changed unexpectedly'
        results.append({'res_m': resolution, 'n': int(valid.sum()),
                        'p5_saved_rmse_m': saved, 'p5_reproduced_rmse_m': recalculated,
                        'domain_core_rmse_m': rmse, 'difference_m': rmse-saved,
                        'matches_p5_0p001': abs(rmse-saved) <= 0.001,
                        'bias_m': float(delta[valid].mean()),
                        'changed_native_pixels': int(changed.sum()),
                        'changed_interior_pixels': int((changed & ~boundary).sum())})
    return results


def observers(root):
    with (root / 'data/verification/checkpoints_verification.csv').open(newline='') as handle:
        points = [p for p in csv.DictReader(handle) if p['group'] == 'B' and p['final_decision'] == 'keep']
    assert len(points) == len({p['point_id'] for p in points}) == 15
    output = root / 'data/processed/pre_svf'
    rows = []
    counts = {(r, cls): 0 for r in RESOLUTIONS for cls in ('open', 'narrow', 'contrast')}
    ndsm = []
    for p in points:
        x, y = float(p['x_2326']), float(p['y_2326'])
        with rasterio.Env(GDAL_PAM_ENABLED='NO'), rasterio.open(output / raster_name('dtm', 0.5)) as dtm:
            ground = float(next(dtm.sample([(x, y)]))[0])
            assert ground != dtm.nodata
        row = {'point_id': p['point_id'], 'x': p['x_2326'], 'y': p['y_2326'],
               'dtm05': ground, 'z_obs': ground+1.5}
        for resolution in RESOLUTIONS:
            token = '0p5' if resolution == 0.5 else str(int(resolution))
            with rasterio.Env(GDAL_PAM_ENABLED='NO'), rasterio.open(output / raster_name('dsm', resolution)) as dsm:
                height = float(next(dsm.sample([(x, y)]))[0])
                assert height != dsm.nodata
            buried = height > row['z_obs']
            row['dsm_'+token] = height
            row['buried_'+token] = buried
            counts[resolution, p['class']] += buried
            if resolution == 0.5:
                ndsm.append(height-ground)
                assert abs(height-ground-float(p['nDSM_pt_m'])) < 1e-12
        rows.append(row)
    for path in [output / 'observers.csv', root / 'data/verification/observers_pre_svf.csv']:
        with path.open('w', newline='', encoding='utf-8') as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader(); writer.writerows(rows)
    assert (output / 'observers.csv').read_bytes() == (root / 'data/verification/observers_pre_svf.csv').read_bytes()
    summary = [{'res_m': r, **{cls: int(counts[r, cls]) for cls in ('open', 'narrow', 'contrast')},
                'total': int(sum(counts[r, cls] for cls in ('open', 'narrow', 'contrast')))} for r in RESOLUTIONS]
    return rows, summary, {'min_ndsm_m': min(ndsm), 'max_ndsm_m': max(ndsm),
                           'points_above_0p15m': [p['point_id'] for p, h in zip(points, ndsm) if h > 0.15]}


def markdown_table(rows):
    keys = list(rows[0])
    return '| '+' | '.join(keys)+' |\n| '+' | '.join(['---']*len(keys))+' |\n'+ '\n'.join(
        '| '+' | '.join(f'{row[k]:.6f}' if isinstance(row[k], float) else str(row[k]) for k in keys)+' |' for row in rows)


def execute_notebook(root):
    """Execute with the project kernel, independently of global Jupyter kernels."""
    import os
    import sys
    import tempfile
    import nbformat
    from nbclient import NotebookClient
    from jupyter_client import KernelManager
    from jupyter_client.kernelspec import KernelSpecManager
    assert Path(sys.prefix).resolve() == (root / '.venv').resolve(), 'Run with .venv/bin/python'
    path = root / 'notebooks/02_pre_svf_setup.ipynb'
    notebook = nbformat.read(path, as_version=4)
    with tempfile.TemporaryDirectory(prefix='pre-svf-kernel-') as temporary:
        kernel = Path(temporary) / 'python3'
        kernel.mkdir()
        (kernel / 'kernel.json').write_text(json.dumps({
            'argv': [str(root / '.venv/bin/python'), '-m', 'ipykernel_launcher', '-f', '{connection_file}'],
            'display_name': 'Project .venv', 'language': 'python'}))
        manager = KernelManager(kernel_name='python3', kernel_spec_manager=KernelSpecManager(
            kernel_dirs=[temporary], ensure_native_kernel=False))
        client = NotebookClient(notebook, km=manager, timeout=300, record_timing=False)
        env = os.environ.copy()
        env.update(GDAL_PAM_ENABLED='NO', PYTHONDONTWRITEBYTECODE='1',
                   IPYTHONDIR=temporary+'/ipython', MPLCONFIGDIR=temporary+'/matplotlib')
        client.execute(cwd=str(root), env=env)
    nbformat.write(notebook, path)
    print('Executed and saved:', path.relative_to(root))


if __name__ == '__main__':
    root = next(p for p in [Path.cwd(), *Path.cwd().parents]
                if (p / 'config/study_area.json').exists())
    execute_notebook(root)
