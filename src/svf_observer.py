"""Fixed-height SVF on UMEP's digital rays and 153-patch horizontal weights."""
import numpy as np


def horizon_svf(dsm, resolution, row, col, z_obs, patches, buried_is_solid=True):
    """Keep the supplied receptor height; the containing cell sets raster support.

    Horizontal sub-pixel position is unresolved by this digital-ray convention,
    exactly as for UMEP surface-map sampling. No bilinear interpolation is used.
    A receptor below its own opaque DSM column has zero visible sky by convention.
    """
    values = np.asarray(dsm)
    assert np.isfinite(values).all() and np.isfinite(z_obs)
    assert 0 <= row < values.shape[0] and 0 <= col < values.shape[1]
    if buried_is_solid and values[row, col] > z_obs:
        return 0.0
    indices = np.arange(1, max(values.shape)+1, dtype=float)
    horizons = {}
    result = 0.0
    for altitude, azimuth, weight in patches:
        if azimuth not in horizons:
            angle = azimuth*np.pi/180
            sine, cosine = np.sin(angle), np.cos(angle)
            tangent = np.tan(angle)
            with np.errstate(divide='ignore', invalid='ignore'):
                if np.pi/4 <= angle < 3*np.pi/4 or 5*np.pi/4 <= angle < 7*np.pi/4:
                    dc = np.sign(sine)*indices
                    dr = -np.sign(cosine)*np.abs(np.round(indices/tangent))
                    distance = np.abs(1/sine)*indices*resolution
                else:
                    dc = np.sign(sine)*np.abs(np.round(indices*tangent))
                    dr = -np.sign(cosine)*indices
                    distance = np.abs(1/cosine)*indices*resolution
            rr = row+dr.astype(int)
            cc = col+dc.astype(int)
            inside = (rr >= 0) & (rr < values.shape[0]) & (cc >= 0) & (cc < values.shape[1])
            slopes = (values[rr[inside], cc[inside]]-z_obs)/distance[inside]
            horizons[azimuth] = max(0.0, float(slopes.max(initial=0.0)))
        if horizons[azimuth] <= np.tan(altitude*np.pi/180):
            result += weight
    return float(np.clip(result, 0, 1))
