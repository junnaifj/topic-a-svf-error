"""Unchanged block_mean function from P5 notebook, cell 6.

Function-source SHA256: cbfcf03bda9eb09cfadaf3853d0e0efb38dcf46164f5f44a177987f8ad5395fc
"""
import numpy as np
from rasterio.transform import Affine


def block_mean(source, source_transform, target_res):
    native_res = source_transform.a
    ratio = target_res / native_res
    k = int(round(ratio))
    if k < 1 or not np.isclose(ratio, k, rtol=0, atol=1e-12):
        raise ValueError('Target resolution must be an integer multiple of source resolution')
    rows, cols = source.shape
    nr, nc = (rows + k - 1) // k, (cols + k - 1) // k
    padded = np.full((nr * k, nc * k), np.nan, dtype='float64')
    padded[:rows, :cols] = source
    blocks = padded.reshape(nr, k, nc, k)
    count = np.isfinite(blocks).sum(axis=(1, 3))
    total = np.nansum(blocks, axis=(1, 3))
    mean = np.divide(total, count, out=np.full(total.shape, np.nan), where=count > 0)
    target_transform = source_transform * Affine.scale(k, k)
    return dict(z=mean, count=count, coverage=count / (k * k), k=k,
                transform=target_transform, res=float(target_res))
