# Classification intermediates

Feature caches and baseline metrics for the monthly land-cover classifier. Data files are
git-ignored; this README is tracked.

## `features_<year>.nc`

One cached feature stack per label year, built on `utm28_30m` from monthly inputs:

- Sentinel-2 indices, 2016-01 to 2025-12
- Sentinel-1 ascending sigma0, 2016-01 to 2025-12
- static GLO-30 DEM, slope, HAND, DeltaDTM, and DeltaDTM HAND
- 24-month causal window, minimum 6 usable months, statistics mean/min/max

Built on 2026-12-10 with:

```sh
python scripts/build_landcover_features.py --year 2020
```

`features_2020.nc` holds 62 features for 2020-01 to 2020-12, 307 × 354 cells, 233 MB.

## `baseline_<year>.json`

Spatial-block cross-validation report for the baseline gradient-boosted classifier, including
per-class precision, recall, F1, and IoU plus the majority-class reference. Produced with:

```sh
python scripts/run_landcover_baseline.py --year 2020 --pixel-fraction 0.5
```

The 2020 run used 652,032 pixel-month rows, 1 km blocks, and 5 folds. It scored 0.831 accuracy,
0.738 kappa, and 0.687 macro F1 against the Géo Sénégal 2020 labels. That is an in-year score on
weak, polygon-derived labels, not an independent accuracy estimate.
