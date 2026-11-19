"""Execute the SVF notebook in the project kernel; the engine uses .venv-svf."""
from pathlib import Path
import json
import os
import sys
import tempfile
import nbformat
from nbclient import NotebookClient
from jupyter_client import KernelManager
from jupyter_client.kernelspec import KernelSpecManager


def main():
    root = Path(__file__).resolve().parents[1]
    assert Path(sys.prefix).resolve() == (root/'.venv').resolve()
    path = root/'notebooks/03_svf_S_F.ipynb'
    notebook = nbformat.read(path, as_version=4)
    with tempfile.TemporaryDirectory(prefix='svf-kernel-') as temporary:
        kernel = Path(temporary)/'python3'
        kernel.mkdir()
        (kernel/'kernel.json').write_text(json.dumps({
            'argv': [str(root/'.venv/bin/python'), '-m', 'ipykernel_launcher', '-f', '{connection_file}'],
            'display_name': 'Project .venv', 'language': 'python'}))
        manager = KernelManager(kernel_name='python3', kernel_spec_manager=KernelSpecManager(
            kernel_dirs=[temporary], ensure_native_kernel=False))
        client = NotebookClient(notebook, km=manager, timeout=14400, record_timing=False)
        env = os.environ.copy()
        env.update(GDAL_PAM_ENABLED='NO', PYTHONDONTWRITEBYTECODE='1',
                   IPYTHONDIR=temporary+'/ipython', MPLCONFIGDIR=temporary+'/matplotlib')
        client.execute(cwd=str(root), env=env)
    nbformat.write(notebook,path)
    print('Executed and saved:',path)


if __name__ == '__main__':
    main()
