# UMEP SVF audit

Date: 2026-10-27
QGIS: 4.2.3-Belém do Pará
Plugins: {'UMEP': '4.6', 'processing_umep': '3.0'}
Algorithm ID: umep:Urban Geometry: Sky View Factor
Name: Urban Geometry: Sky View Factor
Run from: QGIS GUI Python Console (headless qgis_process cannot load UMEP: llvmlite signing)

## Parameters (name | label | type | default | optional)

- INPUT_DSM | Input building and ground DSM | raster | default=None | optional=False
- INPUT_CDSM | Vegetation canopy DSM | raster | default= | optional=True
- TRANS_VEG | Transmissivity of light through vegetation (%): | number | default=3 | optional=True
- INPUT_TDSM | Vegetation trunk zone DSM | raster | default= | optional=True
- INPUT_THEIGHT | Trunk zone height (percent of canopy height) | number | default=25.0 | optional=True
- ANISO | Use method with 153 shadow images instead of 655. Required for anisotropic sky scheme (SOLWEIG v2022a)
and wall surface temperature scheme (SOLWEIG v2025a) | boolean | default=True | optional=False
- WALL_SCHEME | Use parameterization scheme for wall surface temperatures (Wallenberg et al. 2025) | boolean | default=False | optional=False
- KMEANS | Use K-Means to calculate SVF for walls (SOLWEIG v2025a) | boolean | default=True | optional=False
- CLUSTERS | Number of clusters used in K-Means (number of elevations) | number | default=5 | optional=True
- INPUT_DEM | Input DEM used to calculate exact SVFs for wall surface temperature parameterization (SOLWEIG v2025a) | raster | default= | optional=True
- INPUT_SVFHEIGHT | Elevation steps (m) used in SVF calculations for wall surface temperature parameterization scheme
Interpolation will performed if steps are larger than horizontal pixel resolution | number | default=1.0 | optional=True
- OUTPUT_DIR | Output folder for individual raster files | folderDestination | default=None | optional=False
- OUTPUT_FILE | Output sky view factor raster | rasterDestination | default=None | optional=False

## Outputs

- OUTPUT_DIR | Output folder for individual raster files | outputFolder
- OUTPUT_FILE | Output sky view factor raster | outputRaster

## Help text

The Sky View Factor algorithm can be used to generate pixel wise sky view factor (SVF) using ground and building digital surface models (DSM). Optionally, vegetation DSMs could also be used. By definition, SVF is the ratio of the radiation received (or emitted) by a planar surface to the radiation emitted (or received) by the entire hemispheric environment (Watson and Johnson 1987). It is a dimensionless measure between zero and one, representing totally obstructed and free spaces, respectively. The methodology that is used to generate SVF here is described in Lindberg and Grimmond (2010).
-------------
Lindberg F, Grimmond CSB (2010) Continuous sky view factor maps from high resolution urban digital elevation models. Clim Res 42:177–183
Watson ID, Johnson GT (1987) Graphical estimation of skyview-factors in urban environments. J Climatol 7: 193–197------------
Full manual available via the <b>Help</b>-button.
