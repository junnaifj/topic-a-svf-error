"""Standalone S/F SVF experiment. QGIS and its plugin initialiser are never imported."""
from pathlib import Path
from collections import defaultdict
import argparse
import configparser
import csv
import hashlib
import json
import math
import os
import platform
import sys
import time
import numpy as np
import rasterio
from .umep_core import UMEPCore, sha256
from .svf_observer import horizon_svf
from .svf_surface import point_window, cached_surface
from .svf_statistics import summarise

RESOLUTIONS = (0.5, 1, 5, 30)
TOKENS = {0.5: '0p5', 1: '1', 5: '5', 30: '30'}


def write_csv(path, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def tree_hashes(directory):
    return {str(p.relative_to(directory)): sha256(p)
            for p in sorted(directory.rglob('*')) if p.is_file()}


def root_path():
    return next(p for p in [Path.cwd(), *Path.cwd().parents]
                if (p / 'config/domain_spec.json').exists())


def load_inputs(root):
    output = root / 'data/processed/svf_sf'
    output.mkdir(exist_ok=True)
    info = {'rasters': {}, 'points': []}
    sources = {}
    for resolution, token in TOKENS.items():
        path = root / f'data/processed/pre_svf/dsm_{token}m.tif'
        sources[str(path.relative_to(root))] = sha256(path)
        with rasterio.Env(GDAL_PAM_ENABLED='NO'), rasterio.open(path) as src:
            assert src.crs.to_epsg() == 2326 and src.res == (resolution, resolution)
            values = src.read(1, masked=True).astype('float64').filled(np.nan)
            assert np.isfinite(values).all()
            np.save(output / f'input_dsm_{token}.npy', values)
            info['rasters'][token] = {'resolution': resolution, 'origin': [src.transform.c, src.transform.f],
                                     'shape': list(src.shape), 'min': float(values.min()), 'max': float(values.max())}
    observer_path = root / 'data/processed/pre_svf/observers.csv'
    verification = root / 'data/verification/checkpoints_verification.csv'
    for path in [observer_path, verification, root/'data/processed/pre_svf/dtm_0p5m.tif', root/'config/domain_spec.json']:
        sources[str(path.relative_to(root))] = sha256(path)
    with observer_path.open(newline='') as handle:
        points = list(csv.DictReader(handle))
    with verification.open(newline='') as handle:
        selected = [p for p in csv.DictReader(handle) if p['group'] == 'B' and p['final_decision'] == 'keep']
    assert len(points) == len(selected) == 15
    assert [p['point_id'] for p in points] == [p['point_id'] for p in selected]
    for point, original in zip(points, selected):
        assert (point['x'], point['y']) == (original['x_2326'], original['y_2326'])
        assert float(point['z_obs']) == float(point['dtm05'])+1.5
        point['class'] = original['class']
    info['points'] = points
    (output/'input_info.json').write_text(json.dumps(info, indent=2)+'\n')
    return info, sources


def synthetic_tests(core):
    patches = core.patches()
    plane = np.zeros((21, 21))
    canyon = np.where(np.abs(np.arange(121)-60)[None, :] >= 10, 20.0, 0.0)+np.zeros((401, 1))
    results = []
    for name, values, index in [('flat', plane, (10, 10)), ('canyon', canyon, (200, 60))]:
        expected = 1.0 if name == 'flat' else float(np.cos(np.arctan(2)))
        start = time.perf_counter()
        surface = core.run(values, 1)
        seconds = time.perf_counter()-start
        results.append({'test': name, 'scenario': 'S', 'svf': float(surface[index]),
                        'target': expected, 'seconds': seconds})
        start = time.perf_counter()
        fixed = horizon_svf(values, 1, *index, 0.0, patches)
        results.append({'test': name, 'scenario': 'F', 'svf': fixed,
                        'target': expected, 'seconds': time.perf_counter()-start})
    for record in results:
        record['pass'] = record['svf'] > 0.99 if record['test'] == 'flat' else abs(record['svf']-record['target']) <= 0.03
    return results


def full_and_windows(core, root, info):
    output = root/'data/processed/svf_sf'
    for token in ('30', '5', '1'):
        values = np.load(output/f'input_dsm_{token}.npy', mmap_mode='r')
        result, _ = cached_surface(core, values, info['rasters'][token]['resolution'], output, 'S_full_'+token)
        del result
    # Gate the window approximation at every point before relying on native windows.
    full = np.load(output/'S_full_1.npy', mmap_mode='r')
    window_validation = []
    values = np.load(output/'input_dsm_1.npy', mmap_mode='r')
    spec = info['rasters']['1']
    for point in info['points']:
        x, y = float(point['x']), float(point['y'])
        window, row, col, geometry = point_window(values, spec['origin'], 1, x, y, 240)
        result, _ = cached_surface(core, window, 1, output, 'S_'+point['point_id']+'_1_b240')
        global_row = math.floor((spec['origin'][1]-y))
        global_col = math.floor((x-spec['origin'][0]))
        whole, local = float(full[global_row, global_col]), float(result[row, col])
        window_validation.append({'point_id': point['point_id'], 'full_svf': whole,
                                  'window_svf': local, 'abs_difference': abs(whole-local)})
        del result
    write_csv(root/'data/verification/svf_window_validation.csv', window_validation)
    maximum = max(p['abs_difference'] for p in window_validation)
    assert maximum < 0.005, f'Native window approximation not accepted: 1 m maximum difference {maximum}'
    native = np.load(output/'input_dsm_0p5.npy', mmap_mode='r')
    for point in info['points']:
        window, _, _, _ = point_window(native, info['rasters']['0p5']['origin'], 0.5,
                                       float(point['x']), float(point['y']), 240)
        result, _ = cached_surface(core, window, 0.5, output, 'S_'+point['point_id']+'_0p5_b240')
        del result
    return window_validation


def buffer_tests(core, root, info):
    output = root/'data/processed/svf_sf'
    rows = []
    f_seconds = 0.0
    for resolution in (30, 5):
        token = TOKENS[resolution]
        values = np.load(output/f'input_dsm_{token}.npy', mmap_mode='r')
        spec = info['rasters'][token]
        for point in info['points']:
            for buffer in (120, 180, 240):
                window, row, col, geometry = point_window(values, spec['origin'], resolution,
                    float(point['x']), float(point['y']), buffer)
                result, _ = cached_surface(core, window, resolution, output,
                    f'S_{point["point_id"]}_{token}_b{buffer}')
                s = float(result[row, col]); del result
                start = time.perf_counter()
                f = horizon_svf(window, resolution, row, col, float(point['z_obs']), core.patches())
                f_seconds += time.perf_counter()-start
                for scenario, svf in [('S', s), ('F', f)]:
                    rows.append({'point_id': point['point_id'], 'class': point['class'],
                                 'res_m': resolution, 'buffer_m': buffer, 'scenario': scenario, 'svf': svf,
                                 'west': geometry['bounds'][0], 'south': geometry['bounds'][1],
                                 'east': geometry['bounds'][2], 'north': geometry['bounds'][3]})
    write_csv(root/'data/verification/svf_buffer_convergence.csv', rows)
    differences = []
    for point in info['points']:
        for resolution in (30, 5):
            for scenario in ('S', 'F'):
                selected = {r['buffer_m']: r['svf'] for r in rows if r['point_id'] == point['point_id']
                            and r['res_m'] == resolution and r['scenario'] == scenario}
                buried = point['buried_'+TOKENS[resolution]] == 'True'
                valid = scenario != 'F' or not buried
                differences.append({'point_id': point['point_id'], 'res_m': resolution,
                                    'scenario': scenario, 'n': int(valid), 'buried': buried,
                                    'svf120': selected[120] if valid else None,
                                    'svf180': selected[180] if valid else None,
                                    'svf240': selected[240] if valid else None,
                                    'abs_delta240_180': abs(selected[240]-selected[180]) if valid else None})
    return rows, differences, f_seconds


def point_results(core, root, info):
    output = root/'data/processed/svf_sf'
    rows, validation = [], []
    f_seconds = 0.0
    for resolution in RESOLUTIONS:
        token = TOKENS[resolution]
        values = np.load(output/f'input_dsm_{token}.npy', mmap_mode='r')
        spec = info['rasters'][token]
        full_surface = None if resolution == 0.5 else np.load(output/f'S_full_{token}.npy', mmap_mode='r')
        for point in info['points']:
            x, y = float(point['x']), float(point['y'])
            if resolution == 0.5:
                local, row, col, _ = point_window(values, spec['origin'], resolution, x, y, 240)
                surface = np.load(output/f'S_{point["point_id"]}_0p5_b240.npy', mmap_mode='r')
                s = float(surface[row, col])
            else:
                local = values
                row = math.floor((spec['origin'][1]-y)/resolution)
                col = math.floor((x-spec['origin'][0])/resolution)
                s = float(full_surface[row, col])
            assert float(local[row, col]) == float(point['dsm_'+token])
            buried = float(local[row, col]) > float(point['z_obs'])
            assert buried == (point['buried_'+token] == 'True')
            start = time.perf_counter()
            f = horizon_svf(local, resolution, row, col, float(point['z_obs']), core.patches())
            f_seconds += time.perf_counter()-start
            for scenario, svf in [('S', s), ('F', f)]:
                rows.append({'point_id': point['point_id'], 'class': point['class'], 'res_m': resolution,
                             'scenario': scenario, 'svf': svf, 'dsvf_vs_0p5': None, 'buried': buried})
            if resolution == 0.5:
                start = time.perf_counter()
                f0 = horizon_svf(local, resolution, row, col, float(local[row, col]), core.patches())
                f_seconds += time.perf_counter()-start
                validation.append({'point_id': point['point_id'], 'S_0p5': s, 'F_height0': f0,
                                   'abs_difference': abs(s-f0)})
    baseline = {(r['point_id'], r['scenario']): r['svf'] for r in rows if r['res_m'] == 0.5}
    for row in rows:
        row['dsvf_vs_0p5'] = row['svf']-baseline[row['point_id'], row['scenario']]
    write_csv(root/'data/verification/svf_points.csv', rows)
    write_csv(root/'data/verification/svf_height0_validation.csv', validation)
    means = summarise(rows)
    write_csv(root/'data/verification/svf_class_summary.csv', means)
    exceptions = []
    roundoff = []
    for s in rows:
        if s['scenario'] != 'S' or s['buried']:
            continue
        f = next(r for r in rows if r['point_id'] == s['point_id'] and r['res_m'] == s['res_m'] and r['scenario'] == 'F')
        difference = f['svf']-s['svf']
        if difference < 0:
            record = {'point_id': s['point_id'], 'res_m': s['res_m'], 'F_minus_S': difference}
            (exceptions if difference < -1e-12 else roundoff).append(record)
    return rows, validation, means, exceptions, roundoff, f_seconds


def run(root):
    assert Path(sys.prefix).resolve() == (root/'.venv-svf').resolve(), 'Run the engine in .venv-svf'
    start = time.perf_counter()
    core = UMEPCore()
    plugin_before = tree_hashes(core.plugin)
    info, input_hashes = load_inputs(root)
    tests = synthetic_tests(core)
    windows = full_and_windows(core, root, info)
    convergence, buffer_differences, buffer_f_seconds = buffer_tests(core, root, info)
    rows, validation, means, exceptions, roundoff, f_seconds = point_results(core, root, info)
    plugin_after = tree_hashes(core.plugin)
    assert plugin_before == plugin_after
    for relative, expected in input_hashes.items():
        assert sha256(root/relative) == expected, relative
    ids = {p['point_id'] for p in info['points']}
    assert len(rows) == 120 and {r['point_id'] for r in rows} == ids
    assert all(np.isfinite(r['svf']) and 0 <= r['svf'] <= 1 for r in rows)
    version = configparser.ConfigParser()
    version.read(core.plugin.parent/'UMEP/metadata.txt')
    core.provenance['UMEP_version'] = version['general']['version']
    source_digest = hashlib.sha256(json.dumps(plugin_before, sort_keys=True).encode()).hexdigest()
    cache_metadata = [json.loads(p.read_text()) for p in (root/'data/processed/svf_sf').glob('S_*.json')]
    runtimes = {'surface_core_seconds': float(sum(p['seconds'] for p in cache_metadata)),
                'F_points_and_height0_seconds': f_seconds, 'F_buffer_seconds': buffer_f_seconds,
                'synthetic_seconds': float(sum(p['seconds'] for p in tests)),
                'assembly_wall_seconds_this_run': time.perf_counter()-start,
                'surface_map_calls': len(cache_metadata),
                'surface_calls': cache_metadata}
    checks = [
        {'criterion': 'P1', 'status': 'PASS', 'evidence': f'Unchanged core ran; {len(plugin_before)} plugin files unchanged'},
        {'criterion': 'P2', 'status': 'PASS' if all(r['pass'] for r in tests) else 'FAIL', 'evidence': tests},
        {'criterion': 'P3', 'status': 'PASS' if max(r['abs_difference'] for r in windows)<0.005 else 'FAIL',
         'evidence': max(r['abs_difference'] for r in windows)},
        {'criterion': 'P4', 'status': 'PASS' if max(r['abs_difference'] for r in validation)<0.02 else 'FAIL',
         'evidence': max(r['abs_difference'] for r in validation)},
        {'criterion': 'P5', 'status': 'PASS' if all(r['abs_delta240_180']<0.01 for r in buffer_differences if r['n']) else 'FAIL',
         'evidence': max(r['abs_delta240_180'] for r in buffer_differences if r['n'])},
        {'criterion': 'P6', 'status': 'PASS', 'evidence': '120 finite SVFs in [0,1]; exactly 15 frozen B IDs'},
        {'criterion': 'P7', 'status': 'PASS' if not exceptions else 'FAIL',
         'evidence': {'exceptions': exceptions, 'roundoff_only': roundoff, 'tolerance': 1e-12}},
        {'criterion': 'P8', 'status': 'POST-COMMIT CHECK', 'evidence': 'Final Git and complete protected-file hashes checked after commit'}]
    report = {'provenance': core.provenance, 'plugin_tree_sha256_before': source_digest,
              'plugin_tree_sha256_after': hashlib.sha256(json.dumps(plugin_after, sort_keys=True).encode()).hexdigest(),
              'input_hashes': input_hashes, 'python': sys.version, 'numpy': np.__version__, 'rasterio': rasterio.__version__,
              'venv': str(Path(sys.prefix)), 'numpy_location': np.__file__,
              'patches': core.patches(), 'synthetic': tests, 'window_validation': windows,
              'height0_validation': validation, 'buffer_differences': buffer_differences,
              'class_means': means, 'runtimes': runtimes, 'checks': checks}
    (root/'data/processed/svf_sf/results.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({'checks': checks, 'class_means': means,
                      'runtimes': {k:v for k,v in runtimes.items() if k != 'surface_calls'}}, indent=2), flush=True)
    return report


if __name__ == '__main__':
    run(root_path())
