# Diattang salinization monitor

This project owns its configuration, AOI, data, scripts, documentation, and
models under `projects/diattang/`. Run project commands from this directory.

## Inputs and dates

- Sentinel-2 monthly median composites and Sentinel-1 ascending monthly
  composites cover 2016-01-01 to 2025-12-01.
- CHIRPS and ERA5-Land monthly outputs cover 2016-01-01 to 2025-12-01.
  Their native grids are coarse and must not be treated as 30 m observations.
- HAND inputs use Copernicus GLO-30 elevations from 2011 to 2015 or the
  deltaDTM product published in 2024, with no single acquisition date.
- Géo Sénégal reference maps use 2015 and 2020 reference years; no acquisition
  date is published. They are weak land-cover labels, not salinity observations.

The current configured monthly window ends in 2025-12-01. Refresh source data
through the latest complete month before forecasting the current next month.

## Environment

Create the project environment and install dependencies from this directory:

```sh
python3 -m venv diattang-venv
diattang-venv/bin/pip install -r requirements.txt
diattang-venv/bin/pip install -e ../../../soberana-toolkit
```

The editable Toolkit install supplies shared grid and classification helpers.

## Forecast

The forecast target is the risk map itself, not individual indices. A monthly
whole-scene risk score averages direction-adjusted CRSI (inverted), SI3,
and NDMI (inverted) from Sentinel-2 composites covering 2016-01-01 to
2025-12-01, with fixed 2nd–98th percentile scaling. No land-cover map enters the
score. Next month's score is forecast directly per pixel; HAND stays a separate
static layer (DeltaDTM published 2024, no single acquisition date published).

Rolling-origin backtest targets cover 2024-01-01 to 2025-12-01. MAE:
persistence 0.0633, direct Kalman on risk 0.0462, indirect index forecasting
0.0471, same-month climatology 0.0466, climatology plus AR(1) anomaly 0.0419.
Selected forecast is anomaly AR(1).
No independent EC/ECe labels exist for validating salinity prediction; scores
measure proxy forecasting only. See `docs/FORECAST.md`.

Current inputs end 2025-12-01, so configured output targets 2026-01-01. It is a
historical one-step forecast, not a current operational forecast.

```sh
diattang-venv/bin/python -m soberana_toolkit.forecast.steps --config config/forecast/risk.yaml
diattang-venv/bin/python -m soberana_toolkit.forecast.backtest_run --config config/forecast/risk.yaml
diattang-venv/bin/python -m soberana_toolkit.forecast.run --config config/forecast/risk.yaml
```

Step products for browser inspection: monthly `risk_score` and causal filter
`risk_diagnostics` (2016-01-01 to 2025-12-01), plus static
`risk_seasonal_features` with CHIRPS-derived seasons (wet May–October, dry
November–April, from monthly precipitation 2016-01-01 to 2025-12-01). The
January 2026 validation composite and observed risk map
(`data/validation/`, `risk_observed_2026_01`) allow direct forecast-vs-observed
comparison in the browser snapshot diff.

## Browser

From this directory, run the shared Toolkit browser against Diattang products:

```sh
PYTHONPATH=../../../soberana-toolkit/src \
  diattang-venv/bin/python -m streamlit run \
  ../../../soberana-toolkit/src/soberana_toolkit/serve/app.py
```
