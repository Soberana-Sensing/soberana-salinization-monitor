# Observed risk, January 2026

Observed whole-scene risk proxy for 2026-01-01, computed from the January 2026
validation Sentinel-2 composite in `data/validation/s2_l2a_monthly_2026_01/`
using the same pipeline parameters, scaling bounds (from the main series
2016-01-01 to 2025-12-01), and weights as the forecast. Compare it against
`risk_forecast` variants (target 2026-01-01) with the browser snapshot diff.

Run from `projects/diattang`:

```sh
diattang-venv/bin/python -m soberana_toolkit.forecast.observed --config config/forecast/risk.yaml
```
