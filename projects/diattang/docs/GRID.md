# Spatial grid contract

Every served spatial raster under `data/derived/` uses `utm28_30m`: EPSG:32628, 30 m pixels,
354 columns by 307 rows, ascending x and y coordinates, and pixel-edge bounds west 351840 m,
south 1425360 m, east 362460 m, north 1434570 m. The bounds cover the Diattang AOI. The grid
definition in `config/grids/utm28_30m.yaml` is authoritative.

This includes Sentinel-1 and Sentinel-2 monthly rasters for **January 2016–December 2025**,
Dynamic World probabilities for **January 2016–December 2025**, GeoSenegal land-cover references
for **2015** and **2020** (acquisition dates unpublished), Copernicus GLO-30 terrain from source
acquisitions **2011–2015**, and DeltaDTM v1.1 (published **2024**, no single acquisition date
published). CHIRPS and ERA5-Land monthly rasters represent **January 2016–December 2025**.

Resampling puts rasters on common pixel coordinates; it does not add source detail. Continuous
layers use bilinear resampling, while class codes and validity masks use nearest-neighbour
resampling. The source-grid CHIRPS, ERA5-Land, GeoSenegal, GLO-30, and DeltaDTM files that were
replaced are preserved under `data/interim/native_grid/`; their nearby metadata copies retain the
original source-grid provenance.

## Upsampling rule

Downsampling is allowed: a 10 m Sentinel raster becomes 30 m and keeps valid statistics. Upsampling
is not: a raster finer than its native source must never be used for statistics, models, or
calibration.

CHIRPS v2.0 is 0.05° (~5.6 km) and ERA5-Land is 0.1° (~11.1 km). Their 30 m rasters under
`data/derived/chirps_monthly/` and `data/derived/era5_land_monthly/` are display layers, tagged
`usage: visualization_only` in the NetCDF attributes and in `run_metadata.json`. The analysis
products are the source-native EPSG:4326 rasters under `data/interim/native_grid/` and the AOI
daily/monthly tables, which are computed at native scale. Any other coarse source follows the same
rule: mark it visualization-only or keep it on its native grid.

The verifier checks every configured output against the exact extent, coordinates, CRS, and
resolution. It reports declarations that are upsampled as visualization-only warnings, and
undeclared upsampling as errors. Run it for configured datasets and for every raster under
`data/derived/`:

```sh
python -m soberana_toolkit.verify
python -m soberana_toolkit.verify --grid utm28_30m --scan-derived
```

Non-spatial AOI time-series NetCDFs are not raster grids and are skipped by the recursive scan.
HAND routing inputs under `data/interim/hand/` intentionally cover the larger buffered AOI; they
must share the 30 m pixel lattice but have a different extent.
