# Data

Provenance for every dataset the cube carries. Licence terms are in `LICENSING.md`; this file
records what was actually obtained, when, and what had to be done to it.

Last updated 2026-12-14.

## Products on disk

Registry of record: `cube/config/sources.yaml`, written by the pipeline. Sizes are measured.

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
| `dem_glo30` | openEO `COPERNICUS_30` | acquisitions 2011 to 2015 | 30 m | `DEM` | 1 MB |
| `isdasoil` | iSDAsoil S3 COGs, windowed read | epoch 2001-01-01 to 2017-01-01 | 30 m, EPSG:3857 | 10 soil covariates | 5 MB |
| `geosenegal_occsol_2015` | Géo Sénégal land-cover polygons, ND-28-II (Ziguinchor), rasterised | reference year 2015, no acquisition date published | 30 m, EPSG:32628 | `occsol` (12 classes, French and English legend) | 0.4 MB |
| `geosenegal_occsol_2020` | Géo Sénégal land-cover polygons, ND-28-II (Ziguinchor), rasterised | reference year 2020, no acquisition date published | 30 m, EPSG:32628 | `occsol` (12 classes, French and English legend) | 0.4 MB |
| `landcover_monthly` | model output, `landcover_2020.joblib` applied to monthly S1/S2/terrain features | 2016-01 to 2025-12, 120 slices (first valid month 2016-06) | 30 m, EPSG:32628 | `class`, 6 probabilities, `confidence`, `second_class` | 268 MB |
| `salinity_spectral_rules` | Abdikerimova et al. (2026) NDVI/BSI/NDMI thresholds applied to monthly Sentinel-2 indices | 2016-01 to 2025-12, 120 months | 30 m, EPSG:32628 | `class` (NORMA/SALINE/SAND; 0 unknown) | 1.4 MB |
| `salinity_temporal_evidence` | 24-month trailing SALINE-rule frequency and CRSI mean | 2016-01 to 2025-12; first full window ends 2017-12 | 30 m, EPSG:32628 | `saline_frequency_24m`, `crsi_mean_24m` | 31 MB |
| `salinity_temporal_evidence` | 24-month trailing SALINE-rule frequency and CRSI mean | 2016-01 to 2025-12; first full window ends 2017-12 | 30 m, EPSG:32628 | `saline_frequency_24m`, `crsi_mean_24m` | see product README |
| `risk_forecast` | Direct one-month-ahead forecast of whole-scene monthly risk proxy, with Kalman, persistence, and climatology variants | source series 2016-01-01 to 2025-12-01; forecast month 2026-01-01; HAND source published 2024, no single acquisition date published | 30 m, EPSG:32628 | `risk_forecast`, `risk_forecast_kalman`, `risk_forecast_persistence`, `risk_forecast_climatology`, state diagnostics, `HAND` | see product README |
| `risk_score` | Monthly whole-scene risk proxy from CRSI, SI3, BSI, NDMI | 2016-01-01 to 2025-12-01, monthly | 30 m, EPSG:32628 | `risk_score` | see product README |
| `risk_diagnostics` | Causal filtered states of the monthly risk score: level, trend, seasonal amplitude/peak, innovation | 2016-01-01 to 2025-12-01, monthly | 30 m, EPSG:32628 | `risk_filtered_level`, `risk_trend_per_year`, `risk_seasonal_amplitude`, `risk_seasonal_peak_month`, `risk_innovation_zscore` | see product README |
| `risk_seasonal_features` | Dry/wet seasonal medians and contrast of the monthly risk score; seasons from CHIRPS climatology (wet May-Oct, dry Nov-Apr) | risk series 2016-01-01 to 2025-12-01; CHIRPS monthly precipitation 2016-01-01 to 2025-12-01; HAND published 2024, no single acquisition date published | 30 m, EPSG:32628 | `dry_median`, `wet_median`, `dry_minus_wet`, valid counts, `HAND` | see product README |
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
initial 10 km AOI buffer, as an interim routing surface for HAND.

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
- Coarse CLMS products keep native resolution in the source file and are resampled to 30 m only in
  the materialized product, for pixel access.

## Known gaps

- No ECa or ECe ground truth for Diattang. Nothing here can produce a calibrated salinity value;
  indices are proxies until samples exist.
- iSDAsoil has no ECe layer.
- `ELMILOUDI2025.pdf` yields no text without OCR; it is not cited yet.
- BSI is attributed to Rikimaru et al. 2002 but the formula in `cube.yaml` still needs checking
  against the original paper.
- NDRE rests on Barnes et al. 2000, which is not yet in `docs/literature/cards/`.
