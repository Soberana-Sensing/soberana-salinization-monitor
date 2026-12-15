# Innovation diagnostic maps

Per-pixel summaries of monthly standardized innovations from the causal
Kalman filter over the risk series 2016-01-01 to 2025-12-01:

- `innovation_variance`: variance over time. Near 1 if calibrated.
- `innovation_lag1`: lag-1 autocorrelation over time. Near 0 if white.

Monthly innovation maps live in `risk_diagnostics/`; the forecast product
carries final-month innovation and variances. High variance or lag-1 areas
flag where the filter is miscalibrated or missing temporal structure.

Run from `projects/diattang`:

```sh
diattang-venv/bin/python -m soberana_toolkit.forecast.steps --config config/forecast/risk.yaml
```
