# Direct one-month-ahead risk forecast

Status: experimental. The forecast target is a heuristic whole-scene risk
proxy, not soil EC/ECe and not a calibrated salinity probability. Reusable
filter, tuning, score, and climatology code lives in the Toolkit
(`soberana_toolkit.forecast`); this project supplies config, scripts, and data.

## Risk score

For each month, the risk score combines current-month Sentinel-2 indices from
2016-01-01 to 2025-12-01:

- CRSI inverted: low CRSI means higher risk.
- SI3 direct: high SI3 means higher risk.
- NDMI inverted: low NDMI means higher risk.

BSI was removed from the score: SI3 alone carries the bare-salt signal here,
and dropping BSI avoids double-counting bare-soil brightness.

Each index is scaled with fixed scene-wide bounds (2nd and 98th percentiles over
2016-01-01 to 2025-12-01), clipped to [0, 1], direction-adjusted, and averaged
with equal weights. A pixel needs all four components finite. No land-cover map
enters the score. HAND is carried as a separate static layer (DeltaDTM product
published in 2024, no single acquisition date published); it is not part of the
dynamic score and can be added as static susceptibility in the browser risk
builder.

## Forecast methods

Four one-step forecasts are produced for the month after the last input month:

- **Direct Kalman**: per-pixel local linear trend plus annual harmonic filter on
  `logit(risk)`, observations through month `t` only. The filter also returns
  filtered level, level variance, trend per year, seasonal amplitude and peak
  month, last-month innovation z-score, and forecast variances. An RTS smoother
  is not used for forecasting: smoothing through `t+1` would leak the target
  month. Smoothing remains valid only for retrospective feature extraction.
- **Persistence**: last observed risk value carried forward.
- **Climatology**: median risk for the target calendar month over prior years.
- **Anomaly AR(1)** (selected): climatology median plus pooled AR(1)
  persistence of the final anomaly from that climatology, clipped to [0, 1].
  AR coefficients are pooled per HAND quintile from the full history
  (`anomaly` config section; global fallback where HAND is missing).

`risk_forecast` holds the selected method named in
`config/forecast/risk.yaml`. The other methods remain in the file with explicit
suffixes so the choice stays auditable.

## Rolling-origin backtest

Targets cover 2024-01-01 to 2025-12-01. Each forecast uses only observations
before its target month. Evaluation samples every fifth row and column; pixels
are spatially correlated, so counts are not independent sample sizes. An
additional indirect baseline forecasts each index, then applies the risk
formula.

| Method | MAE | RMSE | Bias |
|---|---:|---:|---:|
| Persistence | 0.0633 | 0.0890 | -0.0039 |
| Direct Kalman on risk | 0.0462 | 0.0654 | -0.0011 |
| Indirect index Kalman, then formula | 0.0471 | 0.0652 | +0.0016 |
| Same-month climatology | 0.0466 | 0.0672 | +0.0039 |

Scores above are for the current three-component score (BSI removed).
Direct Kalman is point-ahead of climatology by `0.0004` MAE here, but the
paired month-bootstrap CI on the leakage-safe tuning protocol crosses zero
(see tuning section). The stratum-method experiment at the same stride-5
sampling (training-window bounds) gives anomaly AR(1) MAE `0.0419` versus
climatology `0.0472`, with paired CI entirely negative overall and in every
HAND quintile. Selected forecast is therefore anomaly AR(1). Kalman skill
versus persistence is 27.1%. Climatology uncertainty ships as
`risk_climatology_variance` (variance of prior same-month values): nominal
80%/95% intervals covered 71.2%/87.5% of backtest targets, so climatology
intervals undercover. Kalman intervals covered 86.4%/93.9%. Variances are
usable diagnostics, not calibrated probabilities.

These scores measure forecasting of the proxy score. They do not validate
salinity prediction. No independent EC/ECe samples were available for Diattang
as of 2026-12-14.

## Pipeline steps in the browser

The Toolkit browser cannot run the Kalman filter. Each pipeline step is
therefore exported as its own product under `data/derived/`, so every step is
visible with the browser date slider or as a static layer:

- `risk_score/risk_score.nc`: monthly risk score, 2016-01-01 to 2025-12-01.
- `risk_diagnostics/diagnostics.nc`: causal filtered level, trend, seasonal
  amplitude and peak month, innovation, and cumulative observations for the
  same months, in logit units.
- `risk_seasonal_features/features.nc`: static dry/wet medians and contrast.
  Seasons derive from CHIRPS monthly precipitation climatology over
  2016-01-01 to 2025-12-01: the wettest contiguous six months are wet
  (May–October), the rest dry (November–April). HAND joins this product as
  static context only.
- `risk_forecast/forecast.nc`: one-step forecast variants and variances,
  target month after the final input month.

## Kalman variance tuning attempt

Pooled-likelihood fit of Q (`q_level`, `q_trend`, `q_seas`) with observation
variance fixed at `R = 0.25`, using a custom statsmodels model matching the
production filter. Fit used 504 sampled pixels over 2016-01-01 to 2023-12-01
only, with scaling bounds and standardisation from that window. Scoring used
2024-01-01 to 2025-12-01 targets with standardisation recomputed at each
origin. Full record: `data/interim/forecast/kalman_tuning.json`.

Fitted values on the current three-component series: `q_level = 0.0256`,
`q_trend = 0.0000061` (at the lower bound), `q_seas = 0.000647`, versus
configured `0.00828`, `0.0000061`, `0.000584`. Trend random walk and seasonal
drift are both near zero; the level does the moving.

Backtest MAE on the sampled pixels: tuned Kalman `0.0468`, configured Kalman
`0.0471`, climatology `0.0484`, persistence `0.0640`. Tuned versus configured
CI crosses zero (-0.0015 to +0.0012) and tuned versus climatology CI crosses
zero (-0.0056 to +0.0025), so configured variances and climatology selection
stay. Innovation variance under tuned parameters is `1.07` with lag-1
autocorrelation `0.13`. P0 sensitivity is negligible after 120 months: scaling
P0 by 0.1 or 10 changes the December 2025 forecast by at most `0.006` risk
units on sampled pixels. Earlier four-component fit is superseded.

Baseline MAE differences between protocols decompose into pixel sample and
bounds effects of about `0.0005` each (measured on the earlier
four-component series); climatology used prior years only in both protocols.
Gate comparisons use the tuning protocol numbers.

Variant experiment on the superseded four-component series (same sampled
backtest): trendless one-harmonic MAE `0.0500`, statistically tied with tuned
trend model `0.0506`, so the trend state is removable. Two-harmonic trend
model MAE `0.0441` beats climatology on sampled pixels (bootstrap CI
-0.0084 to -0.0017) with lag-1 autocorrelation `0.16` versus `0.19`. Candidate
for fuller-sample confirmation on the current series before any production
switch; not shipped.

When EC samples exist (earliest campaigns envisaged before and after the 2027
wet season), use them to calibrate the risk-to-salinity mapping: component
weights, HAND weight, thresholds, with spatial block hold-out. Filter variances
stay tuned on the satellite series.

## Innovation diagnostics

Standardized innovations should look like white noise if the filter is
well specified: variance near 1, lag-1 autocorrelation near 0, few tail
events. Three levels ship for inspection:

- Monthly maps in `risk_diagnostics` (2016-01-01 to 2025-12-01): scrub the
  browser date slider to see where and when innovations spike.
- Static per-pixel maps in `risk_innovation_maps`: innovation variance mean
  `0.987` (5th–95th percentile 0.18–3.26), lag-1 mean `0.232` (0.02–0.43).
  Average calibration is good; tails flag pixels where the filter is
  miscalibrated or missing temporal structure.
- Per-origin summaries in `risk_backtest.json`: each origin records direct
  innovation mean, median, variance, and fractions with `|z| > 2` and
  `|z| > 3`. Pooled stats sit in `summary.direct_innovation_pooled`.

Do not reduce innovations to a median per month alone: median near zero can
hide variance miscalibration, spatial cancellation, and leftover
autocorrelation. Diagnostics are shown for inspection, not blended into the
risk score. Executed walkthrough with plots:
`notebooks/kalman_anomaly_diagnostics.ipynb`.

Stratified check (`scripts/diagnose_innovations.py`, output
`data/interim/forecast/innovation_strata.json`, maps over 2016-01-01 to
2025-12-01): miscalibration is structured, not random. By HAND quintile,
median innovation variance falls from `1.61` in the lowest bin
(0–0.34 m, 38.7% of pixels with variance > 2) to `0.28` in the highest
(74.9% with variance < 0.5). By mean-risk quintile it rises from `0.24` to
`1.62`. By seasonal-amplitude quintile it falls from `1.80` (lowest amplitude,
43.7% above 2) to `0.24` (highest, 84.5% below 0.5). Lag-1 exceeds 0.3 mainly
in middle strata (34–44% of pixels), less at extremes (15–21%). Shared
observation/process variances across all pixels are the main limitation:
near-channel, high-risk, weakly seasonal pixels are volatile and
under-modelled, while stable strongly-seasonal pixels are over-smoothed.
Candidate next step is stratum-specific variance tuning, gated by the same
rolling-origin backtest.

Anomaly residuals look whiter than Kalman innovations. On the full monthly
series 2016-01-01 to 2025-12-01, pooled AR(1) coefficient for climatology
anomalies is `0.421`. Residual lag-1 autocorrelation falls from `0.416`
(raw anomalies) to `-0.025` after AR(1) removal. Kalman innovation maps
above still show the one-harmonic filter leftover structure; the anomaly
method sidesteps most of it by construction.

## Stratum-wise method comparison

Sampled backtest (stride 15, training-window bounds, targets
2024-01-01 to 2025-12-01, `scripts/compare_stratum_methods.py`; record in
`data/interim/forecast/stratum_methods.json`):

| Method | Overall MAE |
|---|---:|
| Climatology | 0.0484 |
| Kalman 1-harmonic | 0.0471 |
| Kalman 2-harmonic | 0.0437 |
| Climatology + AR(1) anomaly | 0.0434 |
| Persistence | 0.0640 |

Both two-harmonic Kalman and climatology-plus-AR(1)-anomaly beat climatology
overall (month-bootstrap CI entirely negative). By HAND quintile, two-harmonic
wins the two lowest bins by point MAE; anomaly wins the top three. Anomaly
beats climatology with CI entirely negative in every quintile; two-harmonic
does so in bins 0–3, marginal in bin 4.

Confirmed at stride 5 (training-window bounds, record in
`data/interim/forecast/stratum_methods_stride5.json`): anomaly AR(1) MAE
`0.0419` versus climatology `0.0472`, paired CI entirely negative overall
(-0.0072 to -0.0026) and in every HAND quintile, best point MAE in all five
quintiles. It ships as selected method `anomaly_ar1` in Toolkit
`forecast.run` with per-HAND-quintile AR coefficients from config.

## January 2026 observed check

The Sentinel-2 pipeline was rerun for 2026-01-01 to 2026-01-31 with identical
parameters (`config/datasets/s2_l2a_monthly_2026_01.yaml`), writing to
`data/validation/s2_l2a_monthly_2026_01/` so the main series ending
2025-12-01 is untouched. The observed risk map for 2026-01-01
(`data/derived/risk_observed_2026_01/`) uses the same bounds and weights.
In the browser risk-map section, plot the observed snapshot and difference it
against any forecast variant (left minus right).

Single-month comparison over 108,678 shared pixels, forecast minus observed:

| Forecast | MAE | RMSE | Bias |
|---|---:|---:|---:|
| Anomaly AR(1) (selected) | 0.0281 | 0.0445 | +0.0062 |
| Climatology | 0.0437 | 0.0561 | +0.0205 |
| Direct Kalman (configured) | 0.0348 | 0.0600 | -0.0143 |
| Persistence | 0.0809 | 0.1010 | -0.0707 |

One month is a sanity check, not model selection: the 24-target backtest above
still governs the selected method. Persistence fails here because risk rose
sharply from December 2025 into January 2026.

## Rerun after changing the risk definition

Edit `config/forecast/risk.yaml` first: `inputs`, `risk.components`,
`risk.weights` (must sum to 1), percentiles, `model` variances. Then rerun in
this order, all from `projects/diattang`:

1. `forecast.tune` — refits variances on the training window defined in
   `tuning.train_end` and gates against configured variances and climatology
   on the following validation months. Ship new variances in config only if
   the tuned-minus-configured bootstrap CI is entirely negative. Switch
   `selected_forecast` to `kalman` only if tuned-minus-climatology CI is also
   entirely negative.
2. `forecast.backtest_run` — production-protocol scores with final config.
3. `forecast.steps` — regenerates monthly risk score, diagnostics (uses
   config variances), and seasonal features.
4. `forecast.run` — regenerates forecast product for the month after the
   last input month.
5. `forecast.observed` — rebuilds the observed validation-month risk map and
   forecast comparison metrics.

Steps 3–5 use final config variances. Do not evaluate tuned variances on
months already used for fitting. EC samples, when available, calibrate the
risk-to-salinity mapping (weights, HAND weight, thresholds), not filter
variances.

## Run

Run from `projects/diattang`:

```sh
diattang-venv/bin/python -m soberana_toolkit.forecast.steps --config config/forecast/risk.yaml
diattang-venv/bin/python -m soberana_toolkit.forecast.backtest_run --config config/forecast/risk.yaml
diattang-venv/bin/python -m soberana_toolkit.forecast.tune --config config/forecast/risk.yaml
diattang-venv/bin/python -m soberana_toolkit.forecast.run --config config/forecast/risk.yaml
diattang-venv/bin/python -m soberana_toolkit.forecast.observed --config config/forecast/risk.yaml
```

The backtest writes `data/interim/forecast/risk_backtest.json`. The forecast
product writes `data/derived/risk_forecast/forecast.nc` with target month one
month after the final input month. Current inputs end 2025-12-01, so the
configured target is 2026-01-01: a historical one-step forecast, not a current
operational forecast. Refresh monthly inputs before forecasting the present
next month.

Future work, only if the direct score proves limiting: a multivariate latent
salinity/wetness state observed by Sentinel-2 indices and ascending Sentinel-1,
forecast as a single state. That work needs fixed literature-based loadings and
the same rolling-origin comparison before adoption.
