# Validation data

Generated validation inputs live here so experimental months never overwrite
the main derived series. Contents are git-ignored; this README is tracked.

| Folder | Holds | Date |
| --- | --- | --- |
| `s2_l2a_monthly_2026_01/` | January 2026 Sentinel-2 monthly median composite, same pipeline parameters as the main series | 2026-01-01 to 2026-01-31 |

Config: `config/datasets/s2_l2a_monthly_2026_01.yaml` with timeline
`config/timelines/monthly_2026_01.yaml`. The observed risk map built from this
composite lives under `data/derived/risk_observed_2026_01/`.
