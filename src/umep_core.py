"""Load only the installed UMEP NumPy SVF core; never import its QGIS package."""
import ast
import configparser
import hashlib
from pathlib import Path
from types import SimpleNamespace
import numpy as np


def sha256(path):
    result = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''):
            result.update(block)
    return result.hexdigest()


def find_plugin():
    base = Path.home() / 'Library/Application Support/QGIS'
    paths = sorted(base.glob('QGIS*/profiles/*/python/plugins/processing_umep'))
    assert len(paths) == 1, f'Select one installed plugin explicitly: {paths}'
    return paths[0]


def extract(path, names, namespace):
    text = path.read_text()
    tree = ast.parse(text, filename=str(path))
    nodes = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names]
    assert {n.name for n in nodes} == set(names)
    # Execute unchanged function definitions only: no package initialiser or imports.
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), 'exec'), namespace)
    return {node.name: hashlib.sha256(ast.get_source_segment(text, node).encode()).hexdigest()
            for node in nodes}


class Feedback:
    def __init__(self, progress=None):
        self.progress = progress

    def isCanceled(self):
        return False

    def setProgress(self, value):
        if self.progress:
            self.progress(value)

    def setProgressText(self, text):
        pass


class UMEPCore:
    def __init__(self, plugin=None):
        self.plugin = Path(plugin) if plugin else find_plugin()
        self.namespace = {'np': np}
        self.provenance = {'plugin_path': str(self.plugin), 'files': {}, 'function_hashes': {}}
        config = configparser.ConfigParser()
        config.read(self.plugin / 'metadata.txt')
        self.provenance['processing_umep_version'] = config['general']['version']
        functions = [
            ('util/SEBESOLWEIGCommonFiles/create_patches.py', ['create_patches']),
            ('util/shadowingfunctions.py', ['shadowingfunctionglobalradiation']),
            ('functions/svf_functions.py', ['annulus_weight', 'svfForProcessing153'])]
        for relative, names in functions:
            path = self.plugin / relative
            self.provenance['files'][relative] = sha256(path)
            self.provenance['function_hashes'].update(extract(path, names, self.namespace))
        self.namespace['shadow'] = SimpleNamespace(
            shadowingfunctionglobalradiation=self.namespace['shadowingfunctionglobalradiation'])

    def patches(self):
        _, _, edges, altitudes, numbers, _, starts = self.namespace['create_patches'](2)
        result = []
        for band, (altitude, count, start) in enumerate(zip(altitudes, numbers, starts)):
            weight = sum(self.namespace['annulus_weight'](k, count)
                         for k in np.arange(edges[band]+1, edges[band+1]+1))
            for index in range(int(count)):
                azimuth = float(index * (360/count) + start)
                if azimuth > 360:
                    azimuth -= 360
                result.append((float(altitude), azimuth, float(weight)))
        return result

    def run(self, dsm, resolution, progress=None):
        values = np.asarray(dsm, dtype='float64')
        assert values.ndim == 2 and np.isfinite(values).all()
        # Match the GUI wrapper's non-negative-datum treatment without changing its geometry.
        shift = max(0.0, -float(values.min()))
        values = values + shift
        zeros = np.zeros(values.shape)
        with np.errstate(divide='ignore', invalid='ignore'):
            output = self.namespace['svfForProcessing153'](
                values, zeros, zeros.copy(), 1/resolution, 0, resolution, False, None, Feedback(progress))
        svf = output['svf'].copy()
        del output
        assert np.isfinite(svf).all() and np.all((svf >= 0) & (svf <= 1))
        return svf
