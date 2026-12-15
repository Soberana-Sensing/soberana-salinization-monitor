# Data

Provenance for every dataset the cube carries. Licence terms are in `LICENSING.md`; this file
records what was actually obtained, when, and what had to be done to it.

Last updated 2026-12-15.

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
| `chirps_monthly` | GEE `UCSB-CHG/CHIRPS/DAILY` | 2016-01 to 2025-12, 120 months | 0.05° (~5.6 km); 30 m raster is display only | `precipitation` raster, daily and monthly AOI tables | 17.7 MB |
| `era5_land_monthly` | GEE `ECMWF/ERA5_LAND/HOURLY` | 2016-01 to 2025-12, 120 months | 0.1° (~11.1 km); 30 m rasters are display only | 20 variables, daily and monthly AOI tables | 156 MB |
| `landcover_monthly` | model output, `landcover_2020.joblib` applied to monthly S1/S2/terrain features | 2016-01 to 2025-12, 120 slices (first valid month 2016-06) | 30 m, EPSG:32628 | `class`, 6 probabilities, `confidence`, `second_class` | 268 MB |
| `salinity_spectral_rules` | Abdikerimova et al. (2026) NDVI/BSI/NDMI thresholds applied to monthly Sentinel-2 indices | 2016-01 to 2025-12, 120 months | 30 m, EPSG:32628 | `class` (NORMA/SALINE/SAND; 0 unknown) | 1.4 MB |
| `salinity_temporal_evidence` | 24-month trailing SALINE-rule frequency and CRSI mean | 2016-01 to 2025-12; first full window ends 2017-12 | 30 m, EPSG:32628 | `saline_frequency_24m`, `crsi_mean_24m` | 31 MB |
| `salinity_temporal_evidence` | 24-month trailing SALINE-rule frequency and CRSI mean | 2016-01 to 2025-12; first full window ends 2017-12 | 30 m, EPSG:32628 | `saline_frequency_24m`, `crsi_mean_24m` | see product README |
| `risk_forecast` | Direct one-month-ahead forecast of whole-scene monthly risk proxy, with Kalman, persistence, climatology, and anomaly AR(1) variants | source series 2016-01-01 to 2025-12-01; forecast month 2026-01-01; HAND source published 2024, no single acquisition date published | 30 m, EPSG:32628 | `risk_forecast`, `risk_forecast_kalman`, `risk_forecast_persistence`, `risk_forecast_climatology`, `risk_forecast_anomaly_ar1`, `risk_climatology_variance`, state diagnostics, `HAND` | see product README |
| `risk_score` | Monthly whole-scene risk proxy from CRSI, SI3, NDMI | 2016-01-01 to 2025-12-01, monthly | 30 m, EPSG:32628 | `risk_score` | see product README |
| `risk_diagnostics` | Causal filtered states of the monthly risk score: level, trend, seasonal amplitude/peak, innovation | 2016-01-01 to 2025-12-01, monthly | 30 m, EPSG:32628 | `risk_filtered_level`, `risk_trend_per_year`, `risk_seasonal_amplitude`, `risk_seasonal_peak_month`, `risk_innovation_zscore` | see product README |
| `risk_seasonal_features` | Dry/wet seasonal medians and contrast of the monthly risk score; seasons from CHIRPS climatology (wet May-Oct, dry Nov-Apr) | risk series 2016-01-01 to 2025-12-01; CHIRPS monthly precipitation 2016-01-01 to 2025-12-01; HAND published 2024, no single acquisition date published | 30 m, EPSG:32628 | `dry_median`, `wet_median`, `dry_minus_wet`, valid counts, `HAND` | see product README |
| `risk_innovation_maps` | Per-pixel innovation variance and lag-1 autocorrelation of the causal filter over the monthly risk series | 2016-01-01 to 2025-12-01 | 30 m, EPSG:32628 | `innovation_variance`, `innovation_lag1` | see product README |
| `s2_l2a_monthly_2026_01` (validation) | January 2026 Sentinel-2 monthly median composite, same pipeline parameters as the main series; stored under `data/validation/`, not `data/derived/` | 2026-01-01 to 2026-01-31 | 30 m, EPSG:32628 | 15 indices, SCL fractions, `n_valid`, `n_images` | see `data/validation/README.md` |
| `risk_observed_2026_01` | Observed risk map for January 2026 from the validation composite, forecast bounds and weights from 2016-01-01 to 2025-12-01 | 2026-01-01 | 30 m, EPSG:32628 | `risk_observed` | see product README |

The two Géo Sénégal layers are also the weak training labels for `docs/CLASSIFICATION.md`. They are
polygon-derived and near-duplicates, not independent ground truth, so they cannot validate the
classifier they train. `landcover_monthly` is the classifier output; its probabilities are not yet
calibrated, and its accuracy is only known against those same weak labels.

Configured but not yet on disk: `chirps_daily` and `jrc_gsw` (hand downloads), and
`clms_phenology_yearly` (job never started). `s1_grd_monthly` is on disk and usable: the AOI has no
descending acquisitions, so the descending layers are entirely nodata, while the ascending layers
hold valid sigma0 at every pixel in every month from 2016-01 to 2025-12, with 1 to 3 ascending
passes per pixel per month. Use the ascending series and ignore the descending files, which exist
only because the graph writes both orbit tracks.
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
- Salinity proxy classes: Abdikerimova et al. (2026) threshold rules applied independently to each
  monthly Sentinel-2 NDVI, BSI and NDMI composite from 2016-01 to 2025-12. This is a deterministic
  proxy layer, not measured EC/ECe or calibrated salinity probability.
- Salinity temporal evidence: for each target month in 2016-01 to 2025-12, summarize rule-class
  recurrence and CRSI over its complete trailing 24-month window, requiring at least 18 valid
  months. These are screening components, not probabilities.
- Salinity temporal evidence: for each target month in 2016-01 to 2025-12, count rule-class
  observations in the complete trailing 24-month window, requiring at least 18 valid months; also
  compute the corresponding trailing CRSI mean. These are screening components, not probabilities.
- iSDAsoil: uint8 window read, 255 masked, two depth bands used (mean 0-20 cm and mean 20-50 cm).
  Integer scales are applied per layer in `cube/config/datasets/isdasoil.yaml`. The pH and CEC divisors and the bulk-density
  multiplier are the ones still to be checked against the iSDAsoil technical documentation; clay,
  sand, silt, stone and organic carbon are used as delivered.
- Coarse CLMS products keep native resolution in the source file. If materialized at 30 m for
  display, they follow the upsampling rule below and are tagged visualization-only.
- Terrain: GLO-30 slope is Horn at 30 m; HAND fills depressions (edges as outlets), routes D8 flow,
  and marks a channel where upstream area reaches 0.5 km². DeltaDTM uses the same HAND settings and
  is configured to emit Horn slope; its slope layer is not generated yet. Parameters, generated
  dates, and the channel-mask validation are in `docs/TERRAIN.md`.

## Grid and upsampling rule

Every raster that can legitimately live at 30 m uses the fixed `utm28_30m` lattice: EPSG:32628,
354 × 307 cells, bounds west 351840 m, south 1425360 m, east 362460 m, north 1434570 m. See
`docs/GRID.md`.

Downsampling to 30 m is allowed: 10 m Sentinel data becomes 30 m and loses detail, never invents
it. Upsampling is not allowed for analysis: a raster finer than its source is a display layer only
and must never feed statistics, models, or calibration. CHIRPS v2.0 (0.05°, ~5.6 km) and ERA5-Land
(0.1°, ~11.1 km) therefore keep their source-native EPSG:4326 grids as the analysis products. The
30 m copies under `data/derived/chirps_monthly/` and `data/derived/era5_land_monthly/` are
visualization-only, tagged `usage: visualization_only`, and the verifier reports them as such.
The AOI daily and monthly tables are computed at native scale and are safe for models.

Source-native files for CHIRPS, ERA5-Land, GeoSénégal, GLO-30, and DeltaDTM that were replaced
during the 2026-12-09 grid harmonization are preserved under `data/interim/native_grid/`.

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
