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
- BSI direct: high BSI means higher risk.
- NDMI inverted: low NDMI means higher risk.

Each index is scaled with fixed scene-wide bounds (2nd and 98th percentiles over
2016-01-01 to 2025-12-01), clipped to [0, 1], direction-adjusted, and averaged
with equal weights. A pixel needs all four components finite. No land-cover map
enters the score. HAND is carried as a separate static layer (DeltaDTM product
published in 2024, no single acquisition date published); it is not part of the
dynamic score and can be added as static susceptibility in the browser risk
builder.

## Forecast methods

Three one-step forecasts are produced for the month after the last input month:

- **Direct Kalman**: per-pixel local linear trend plus annual harmonic filter on
  `logit(risk)`, observations through month `t` only. The filter also returns
  filtered level, level variance, trend per year, seasonal amplitude and peak
  month, last-month innovation z-score, and forecast variances. An RTS smoother
  is not used for forecasting: smoothing through `t+1` would leak the target
  month. Smoothing remains valid only for retrospective feature extraction.
- **Persistence**: last observed risk value carried forward.
- **Climatology**: median risk for the target calendar month over prior years.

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
| Persistence | 0.0715 | 0.1006 | -0.0062 |
| Direct Kalman on risk | 0.0545 | 0.0744 | -0.0026 |
| Indirect index Kalman, then formula | 0.0536 | 0.0731 | -0.0014 |
| Same-month climatology | 0.0480 | 0.0688 | +0.0109 |

Direct Kalman improves MAE by 23.7% over persistence, but same-month
climatology is better still (32.8% improvement). The seasonal cycle dominates
this monthly score, and level/trend filtering adds little beyond it. Selected
forecast is therefore climatology. With tuned Kalman variances (see tuning
section), direct Kalman MAE on the same stride-5 protocol is `0.0502`, still
behind climatology `0.0480`. Climatology uncertainty now ships as
`risk_climatology_variance` (variance of prior same-month values): nominal
80%/95% intervals covered 72.3%/88.3% of backtest targets, so climatology
intervals undercover. Tuned Kalman intervals covered 87.6%/94.8%. Variances
are usable diagnostics, not calibrated probabilities.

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

Fitted values: `q_level = 0.00828`, `q_trend = 0.0000061` (at the lower bound),
`q_seas = 0.000584`, versus defaults `0.02`, `0.001`, `0.01`. Trend random walk
and seasonal drift are both near zero; the level does the moving.

Backtest MAE on the sampled pixels: tuned Kalman `0.0506`, default Kalman
`0.0552`, climatology `0.0490`, persistence `0.0717`. Tuned beats default
(month-block bootstrap 95% CI for the difference: -0.0088 to -0.0015), but does
not beat climatology (CI: -0.0035 to +0.0068, crosses zero). Tuned values
therefore ship for the retained Kalman variant and filter diagnostics, while
the selected forecast stays climatology. Innovation variance under tuned
parameters is `0.98` with lag-1 autocorrelation `0.19`. P0 sensitivity is
negligible after 120 months: scaling P0 by 0.1 or 10 changes the December 2025
forecast by at most `0.004` risk units on sampled pixels.

Baseline MAEs differ from the first backtest (`0.0480`/`0.0715`) for two
reasons, decomposed experimentally: pixel sample (stride 5 to 15) moves
climatology `0.0480 → 0.0485` and persistence `0.0715 → 0.0712`; training-only
bounds (full-series to 2016-2023 bounds) then move climatology `0.0485 → 0.0490`
and persistence `0.0712 → 0.0717`. Climatology used prior years only in both
protocols. Gate comparisons use the tuning protocol numbers.

Variant experiment (same sampled
backtest): trendless one-harmonic MAE `0.0500`, statistically tied with tuned
trend model `0.0506`, so the trend state is removable. Two-harmonic trend
model MAE `0.0441` beats climatology on sampled pixels (bootstrap CI
-0.0084 to -0.0017) with lag-1 autocorrelation `0.16` versus `0.19`. It is a
candidate for fuller-sample confirmation and production generalisation, not
yet shipped.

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
risk score.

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
| Climatology (selected) | 0.0437 | 0.0580 | +0.0143 |
| Direct Kalman (tuned) | 0.0398 | 0.0668 | -0.0265 |
| Persistence | 0.0957 | 0.1137 | -0.0866 |

One month is a sanity check, not model selection: the 24-target backtest above
still governs the selected method. Persistence fails here because risk rose
sharply from December 2025 into January 2026.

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
