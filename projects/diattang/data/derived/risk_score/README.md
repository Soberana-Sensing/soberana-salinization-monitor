# Monthly risk score

Whole-scene monthly salinity-risk proxy from Sentinel-2 composites covering
2016-01-01 to 2025-12-01 (120 months): direction-adjusted CRSI (inverted), SI3,
BSI, and NDMI (inverted), fixed 2nd–98th percentile scaling over that window,
equal weights. This is the input series for the diagnostics, seasonal features,
and forecast products. Scrub it in the browser with the date slider to see
seasonal movement. Heuristic proxy, not measured EC/ECe.

Run from `projects/diattang`:

```sh
diattang-venv/bin/python -m soberana_toolkit.forecast.steps --config config/forecast/risk.yaml
```
