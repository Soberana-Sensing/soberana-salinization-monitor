# Risk forecast

One-month-ahead forecast of a whole-scene monthly salinity-risk proxy. Input
Sentinel-2 monthly indices cover 2016-01-01 to 2025-12-01. The risk score
averages direction-adjusted CRSI (inverted), SI3, BSI, and NDMI (inverted) with
fixed 2nd–98th percentile scaling over that window. `risk_forecast` holds the
selected method from `config/forecast/risk.yaml`; direct Kalman, persistence,
and climatology variants carry suffixes, with `risk_climatology_variance` for
climatology spread. HAND is a separate static layer from
the DeltaDTM product published in 2024, with no single acquisition date
published, and is not part of the dynamic score.

Current target month is 2026-01-01. Outputs are heuristic proxies, not measured
soil salinity or calibrated probabilities. See `docs/FORECAST.md` for the
rolling-origin backtest and method selection.

Run from `projects/diattang`:

```sh
diattang-venv/bin/python -m soberana_toolkit.forecast.run --config config/forecast/risk.yaml
```
