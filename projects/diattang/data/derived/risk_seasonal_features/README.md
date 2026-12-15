# Risk seasonal features

Static dry/wet summaries of the monthly risk score (2016-01-01 to 2025-12-01).
Seasons come from CHIRPS monthly precipitation climatology over the same
window: wettest contiguous six months are wet (May–October), remaining months
are dry (November–April). Annual composites are season-year medians requiring
at least 3 finite months; seasonal medians require at least 3 valid years.
Variables: dry and wet medians, dry-minus-wet contrast, valid years and
observations per season, plus static HAND context (DeltaDTM published 2024, no
single acquisition date published; HAND is not part of the dynamic score).

Run from `projects/diattang`:

```sh
diattang-venv/bin/python -m soberana_toolkit.forecast.steps --config config/forecast/risk.yaml
```
