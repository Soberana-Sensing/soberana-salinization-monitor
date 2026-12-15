# Risk filter diagnostics

Causal filtered states of the monthly risk score (2016-01-01 to 2025-12-01)
from a per-pixel local-trend plus annual-harmonic Kalman filter on
`logit(risk)`. State at each month uses observations through that month only;
no smoother is applied. Level, trend, and seasonal amplitude are in logit
units. Variables: filtered level and variance, trend per year, seasonal
amplitude and peak month, standardized innovation, cumulative observations.

Run from `projects/diattang`:

```sh
diattang-venv/bin/python -m soberana_toolkit.forecast.steps --config config/forecast/risk.yaml
```
