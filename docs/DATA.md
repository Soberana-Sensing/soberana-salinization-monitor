# Data

Provenance for every dataset the cube carries. Licence terms are in `LICENSING.md`; this file
records what was actually obtained, when, and what had to be done to it.

Last updated 2026-12-09.

## Products on disk

Registry of record: the `run_metadata.json` file written beside each dataset's output. Sizes are
measured.

| Dataset | Origin | Period | Native | Variables | Size |
|---|---|---|---|---|---|
| `s2_l2a_monthly` | openEO `SENTINEL2_L2A` | 2015-06 to 2026-11, 138 months | 30 m | 13 indices | 630 MB |
| `landsat_bimonthly` | openEO `LANDSAT_BIMONTHLY_MOSAIC` | 1997-01 to 2025-11, 174 steps | 30 m | 12 indices | 713 MB |
| `s1_mosaic_monthly` | openEO `SENTINEL1_GLOBAL_MOSAICS` | 2020-01 to 2026-09, 81 months | 30 m | `VV`, `VH` | 63 MB |
| `clms_landcover_yearly` | openEO `CLMS_LC_GLOBAL_100M_YEARLY_V3` | 2015 to 2019 | 100 m | class map + 2 water fractions | 1 MB |
| `clms_water_bodies_monthly` | openEO `CLMS_WB_GLOBAL_100M_MONTHLY_V1` | 2020-10 to 2026-08 | 100 m | `wb`, `qual` | 1 MB |
| `clms_soil_water_daily` | openEO `CLMS_SWI_GLOBAL_12_5KM_DAILY_V4` | 2015 to 2026-09, monthly mean | 12.5 km | `swi010`, `swi040` | 1 MB |
| `clms_lst_tci_10daily` | openEO `CLMS_LST_TCI_GLOBAL_3KM_10DAILY_V3` | 2018 to 2026-09, monthly mean | 3 km | `tci_median`, `tci_max`, `tci_min` | 1 MB |
| `worldcover_2021` | openEO `ESA_WORLDCOVER_10M_2021_V2` | 2021 | 30 m | `MAP` | 1 MB |
| `dem_glo30` | openEO `COPERNICUS_30` | acquisitions 2011 to 2015 | 30 m | `dem`, `slope_deg` | 0.7 MB |
| `dem_glo30_hand` | HAND routed on the buffered GLO-30 DEM | source acquisitions 2011-2015 | 30 m | `HAND`, `channel_mask`, `upstream_area_km2`, `conditioning_delta_m` | 0.5 MB |
| `deltadtm` | DeltaDTM v1.1, GEE Community Catalog | published 2024, no single acquisition date published | 30 m | `dem`, `deltadtm_valid`, `HAND`, `channel_mask`, `upstream_area_km2`, `conditioning_delta_m` | 0.8 MB |
| `isdasoil` | iSDAsoil S3 COGs, windowed read | epoch 2001-01-01 to 2017-01-01 | 30 m, EPSG:3857 | 10 soil covariates | 5 MB |
| `geosenegal_occsol_2015` | Géo Sénégal land-cover polygons, ND-28-II (Ziguinchor), rasterised | reference year 2015, no acquisition date published | 30 m, EPSG:32628 | `occsol` (12 classes, French and English legend) | 0.4 MB |
| `geosenegal_occsol_2020` | Géo Sénégal land-cover polygons, ND-28-II (Ziguinchor), rasterised | reference year 2020, no acquisition date published | 30 m, EPSG:32628 | `occsol` (12 classes, French and English legend) | 0.4 MB |

Configured but not yet on disk: `s1_grd_monthly` (heavy, graph verified only), `clms_phenology_yearly`
(job never started), `chirps_daily`, `era5_land_monthly`, `jrc_gsw` (all hand downloads).
`dem_glo30_hand_buffer` uses Copernicus GLO-30 source acquisitions from 2011 to 2015, over an
initial 10 km AOI buffer, as an interim routing surface for HAND. DeltaDTM's source inputs include
Copernicus GLO-30 acquisitions from 2011-2015, ICESat-2 ATL08 observations from 2018-10-14 to
2023-06-22, GEDI L2A observations from 2019-04-18 to 2023-03-16, and ESA WorldCover 2021.

## Processing applied

- Géo Sénégal land cover: polygons burned onto `utm28_30m` (30 m) by `scripts/build_geosenegal_occsol.py`,
  clipped to `data/aoi/diattang.geojson`. Pixels outside any polygon are NaN. The class scale is not published,
  so the 30 m raster is a rasterisation of vector polygons, not a 30 m observation.
- Sentinel-2: reflectance ×0.0001 before any index. Monthly median per index; no SCL-based cloud
  or shadow masking is applied.
- Landsat: value 255 masked as nodata, reflectance ×0.004. The mosaic is gap-filled, so values are
  not per-pixel observations, and there is no quality band.
- Sentinel-1 mosaics: as delivered, not calibrated. GRD (when run) uses `sigma0-ellipsoid`.
- iSDAsoil: uint8 window read, 255 masked, two depth bands used (mean 0-20 cm and mean 20-50 cm).
  Integer scales are applied per layer in `cube/config/datasets/isdasoil.yaml`. The pH and CEC divisors and the bulk-density
  multiplier are the ones still to be checked against the iSDAsoil technical documentation; clay,
  sand, silt, stone and organic carbon are used as delivered.
- Coarse CLMS products keep native resolution in the source file and are resampled to 30 m only in
  the materialized product, for pixel access.
- Terrain: GLO-30 slope is Horn at 30 m; HAND fills depressions (edges as outlets), routes D8 flow,
  and marks a channel where upstream area reaches 0.5 km². DeltaDTM uses the same HAND settings and
  is configured to emit Horn slope; its slope layer is not generated yet. Parameters, generated
  dates, and the channel-mask validation are in `docs/TERRAIN.md`.

## Validation-only reference data

- Géo Sénégal 1:200,000 topographic sheet `Topo200K_ND-28-II_Ziguinchor_shp.zip`, archive entries
  dated 2017-08-28, no acquisition date published, copied into the repository on 2026-12-04. Its
  `HD_COURS_EAU_SIMPLE_L` watercourse lines (4,306 on the sheet, 50 inside the AOI) are used only to
  check the HAND channel mask. They are not an input to any product.
- The same sheet carries one anthropogenic hydrographic line, one salt-marsh point, and 544
  hydrographic-region polygons. None of them is used yet. `ressources_en_eau.zip` holds boreholes,
  not channels.

## Known gaps

- No ECa or ECe ground truth for Diattang. Nothing here can produce a calibrated salinity value;
  indices are proxies until samples exist.
- iSDAsoil has no ECe layer.
- `ELMILOUDI2025.pdf` yields no text without OCR; it is not cited yet.
- BSI is attributed to Rikimaru et al. 2002 but the formula in `cube.yaml` still needs checking
  against the original paper.
- NDRE rests on Barnes et al. 2000, which is not yet in `docs/literature/cards/`.
