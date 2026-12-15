# Terrain products: slope and HAND

This note records how the terrain layers in this project are made, which parameters were used, and
how the computed channel network compares with the Géo Sénégal hydrographic vectors. The generic
method, formulas and caveats live in the toolkit's
[`docs/terrain.md`](https://github.com/Soberana-Sensing/soberana-toolkit/blob/main/docs/terrain.md).

## Products

All layers sit on `utm28_30m`: EPSG:32628, 30 m pixels, 354 columns by 307 rows, extent west
351840 m, south 1425360 m, east 362460 m, north 1434570 m. The grid contract is in
[`GRID.md`](GRID.md).

| File | Source and date | Variables | Generated |
|---|---|---|---|
| `data/derived/dem_glo30/dem.nc` | Copernicus GLO-30, source acquisitions 2011-2015 | `dem` | 2026-12-01 |
| `data/derived/dem_glo30/slope_deg.nc` | Same GLO-30 job | `slope_deg` | 2026-12-01 |
| `data/derived/dem_glo30/HAND.nc` | Routed on `data/interim/hand/dem_buffer/dem.nc` (GLO-30 2011-2015, 10 km buffer) | `HAND`, `channel_mask`, `upstream_area_km2`, `conditioning_delta_m` | 2026-12-07 |
| `data/derived/deltadtm/deltadtm.nc` | DeltaDTM v1.1, published 2024, no single acquisition date published; inputs include GLO-30 2011-2015, ICESat-2 ATL08 2018-10-14 to 2023-06-22, GEDI L2A 2019-04-18 to 2023-03-16, ESA WorldCover 2021 | `dem`, `deltadtm_valid` | 2026-12-08 |
| `data/derived/deltadtm/HAND.nc` | Routed on `data/interim/hand/deltadtm_buffer/deltadtm.nc` (DeltaDTM over the 10 km buffer) | `HAND`, `channel_mask`, `upstream_area_km2`, `conditioning_delta_m` | 2026-12-08 |
| `data/derived/deltadtm/slope_deg.nc` | **Pending.** The export config requests it as of 2026-12-09; regenerate the DeltaDTM export | `slope_deg` | not yet generated |

The existing `deltadtm.nc` predates the slope setting and contains no `slope_deg` layer. Rerunning
`python -m soberana_toolkit.gee.static_image --config config/datasets/deltadtm.yaml` adds it
without changing the DEM or validity mask.

## Parameters

| Setting | GLO-30 | DeltaDTM |
|---|---|---|
| Slope method | Horn | Horn (configured 2026-12-09) |
| Derivative scale | Native 30 m derivative, no averaging needed at 30 m | Local 3x3 on the 30 m reference lattice |
| HAND stream threshold | 0.5 km² | 0.5 km² |
| Depression filling | Unlimited depth, valid-data edges as outlets | Unlimited depth, valid-data edges as outlets |
| Routing extent | 10 km AOI buffer | 10 km AOI buffer |
| Output mask | Clipped to `data/aoi/diattang.geojson` on the reference grid | Clipped to `data/aoi/diattang.geojson` on the reference grid |
| PyFlwDir | 0.6.0 | 0.6.0 |

The 0.5 km² threshold is a working choice, not a calibrated value. It was carried over from the
toolkit example. Read `channel_mask` and `conditioning_delta_m` before using HAND; large
conditioning deltas mean the routed network is partly an artefact of depression filling.

## How channels are found

HAND does not use any channel vector. Flow directions, upstream area, and channels are derived only
from the elevation model:

```text
buffered DEM
  -> fill depressions, edges as outlets
  -> D8 flow directions
  -> upstream contributing area
  -> channel = area >= 0.5 km2
  -> HAND = elevation above the first downstream channel cell
  -> clip and align to the AOI reference grid
```

On the GLO-30 HAND product this marks 2,171 channel cells, 3.0% of the 71,787 valid cells. On the
DeltaDTM HAND product it marks 1,594 cells, 2.2% of 71,231 valid cells. The computed network is
denser than the 1:200,000 topographic channel lines and should not be read as a surveyed drainage
map.

## Géo Sénégal channel vectors

The raw downloads in `data/raw/geosenegal/` do contain vector channels. The 1:200,000 topographic
sheet `Topo200K_ND-28-II_Ziguinchor_shp.zip` (archive entries dated 2017-08-28, no acquisition date
published, copied into the repository 2026-12-04) has:

| Shapefile | Features on sheet | Content |
|---|---|---|
| `ND-28-II_HD_COURS_EAU_SIMPLE_L.shp` | 4,306 lines | Watercourses, with `PERMANENCE` 1 or 2 and `NOM` for named rivers |
| `ND-28-II_HD_ENTITE_HYDROGRAPHIQUE_ANTHROPIQUE_L.shp` | 1 line | Anthropogenic hydrographic entity |
| `ND-28-II_HD_MARAIS_SALANT_P.shp` | 1 point | Salt marsh |
| `ND-28-II_HD_REGION_HYDRIQUE_S.shp` | 544 polygons | Hydrographic regions, not a channel centreline |

Inside the Diattang AOI the watercourse layer has 50 line features and 42.5 km of line length
(`PERMANENCE` is 1 for 42 features and 2 for 8). There is also a raster channel class: the Géo Sénégal land-cover
maps (`docs/DATA.md`, reference years 2015 and 2020, no acquisition date published) contain
`Cours d'eau`, class 4, with 1,490 pixels inside the AOI in each year.

These vectors are validation material only. No vector layer is an input to HAND, and none should be
burned into the channel mask if the comparison is meant to test the DEM routing.

## Agreement with the vector network

Check run 2026-12-09 on the files above. Method:

1. Rasterise the watercourse lines onto the HAND lattice with nearest semantics.
2. Dilate the computed `channel_mask` by 1, 3 or 10 cells to give 30, 90 or 300 m tolerance.
3. Measure the share of rasterised vector pixels inside the tolerance, and the share of computed
   channel cells within the same distance of a vector line.
4. Compare HAND values on `Cours d'eau` pixels with the AOI median.

| Check | GLO-30 HAND | DeltaDTM HAND |
|---|---|---|
| Computed channel cells | 2,171 | 1,594 |
| Topographic vector pixels within 90 m of a computed channel | 59% | 54% |
| Topographic vector pixels within 300 m | 85% | 82% |
| Computed channels within 90 m of a topographic line | 40% | 48% |
| Computed channels within 300 m of a topographic line | 64% | 70% |
| OCCSOL `Cours d'eau` pixels within 90 m of a computed channel | 60% | 6.5% |
| Median HAND on OCCSOL `Cours d'eau` pixels | 0.03 m | 0.23 m |
| Median HAND over the AOI | 4.31 m | 3.58 m |

The GLO-30 network overlaps the main axes well enough for HAND to be useful as a relative wetness
covariate, but it is not a channel map: most vector lines are within a few hundred metres, not
within one pixel. The DeltaDTM network agrees similarly with the 1:200,000 lines, yet it disagrees
strongly with the land-cover `Cours d'eau` polygons. That is a red flag worth resolving before
using DeltaDTM HAND in a model; inspect the two masks together and check whether the DeltaDTM
depression filling is rerouting the main river reach.

Agreement does not validate the threshold itself. It only shows that the computed network is near
mapped channels. A lower threshold would increase coverage and decrease precision; a higher one
would do the reverse.

### Reproducing the comparison

```python
import geopandas as gpd
import numpy as np
import rioxarray  # noqa: F401
import xarray as xr
from rasterio.features import rasterize
from scipy import ndimage

hand = xr.open_dataset("data/derived/dem_glo30/HAND.nc")
computed = hand["channel_mask"].values == 1
transform = hand.rio.transform(recalc=True)

archive = "data/raw/geosenegal/Topo200K_ND-28-II_Ziguinchor_shp.zip"
lines = gpd.read_file(f"zip://{archive}!ND-28-II_HD_COURS_EAU_SIMPLE_L.shp").to_crs("EPSG:32628")
aoi = gpd.read_file("data/aoi/diattang.geojson").to_crs("EPSG:32628")
lines = gpd.clip(lines, aoi)

vector = rasterize(
    ((geometry, 1) for geometry in lines.geometry),
    out_shape=(hand.sizes["y"], hand.sizes["x"]),
    transform=transform,
    fill=0,
).astype(bool)

for metres in (30, 90, 300):
    cells = metres // 30
    near = ndimage.binary_dilation(computed, iterations=cells)
    coverage = (near & vector).sum() / vector.sum()
    distance = ndimage.distance_transform_edt(~vector) * 30
    precision = (distance[computed] <= metres).mean()
    print(metres, "m: coverage", round(coverage, 3), "precision", round(precision, 3))
```

## Limits

- GLO-30 is a DSM. Canopy and buildings add elevation and therefore slope. HAND on GLO-30 inherits
  those false barriers and depressions.
- DeltaDTM is closer to bare earth, but in tidal flats and wetlands its corrections are least
  certain, which is exactly where this AOI sits.
- The 10 km buffer is not a catchment boundary. Edge outlets can still influence cells near the
  buffer edge after clipping. Test a larger buffer before treating boundary-adjacent HAND as
  stable.
- The channel threshold is a model choice. Report it with any HAND layer, and do not describe the
  mask as observed drainage.
- The vectors are 1:200,000 and carry no acquisition date. They are adequate for a sanity check,
  not for positional accuracy claims at 30 m.
- Slope over this flat delta is dominated by DEM noise. Small differences in `slope_deg` are not
  evidence of real relief. Treat slope as a weak covariate.
