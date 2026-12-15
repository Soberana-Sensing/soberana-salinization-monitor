# Classification intermediates

Feature caches and baseline metrics for the monthly land-cover classifier. Data files are
git-ignored; this README is tracked.

## `features_<year>.nc`

One cached feature stack per target year, built on `utm28_30m` from monthly inputs:

- Sentinel-2 indices, 2016-01 to 2025-12
- Sentinel-1 ascending sigma0, 2016-01 to 2025-12
- static GLO-30 DEM, slope, HAND, DeltaDTM, and DeltaDTM HAND
- 24-month causal window, minimum 6 usable months, statistics mean/min/max

Built on 2026-12-10 for 2016-2025 with:

```sh
python scripts/build_landcover_features.py --year 2020
```

Each file holds 62 features, 307 × 354 cells, and the 12 months of its year. `features_2016.nc` is
144 MB because its first five months are nodata; later yearly caches are 232-233 MB. The 24-month
window has too few observations for 2016-01 to 2016-05. 2016 is also the feature year for the 2015
labels, which have no same-year composite.

## `baseline_<year>.json`

Spatial-block cross-validation report for the baseline gradient-boosted classifier, including
per-class precision, recall, F1, and IoU plus the majority-class reference. Produced with:

```sh
python scripts/run_landcover_baseline.py --year 2020 --pixel-fraction 0.5
```

The 2020 run used 652,032 pixel-month rows, 1 km blocks, and 5 folds. It scored 0.831 accuracy,
0.738 kappa, and 0.687 macro F1 against the Géo Sénégal 2020 labels. That is an in-year score on
weak, polygon-derived labels, not an independent accuracy estimate.

## `transfer_<train>_to_<test>.json`

Same comparison, but the model is fitted on one label year and scored against another. Produced
with:

```sh
python scripts/run_landcover_transfer.py --train-year 2015 --test-year 2020 --pixel-fraction 0.5
```

2015→2020 scores 0.808 accuracy, 0.711 kappa, and 0.746 macro F1. 2020→2015 scores 0.709, 0.549,
and 0.514; the 2015 side uses 2016 features, so the drop mixes label vintage, feature year, and
class priors. Both are agreement between two weak label sets.
