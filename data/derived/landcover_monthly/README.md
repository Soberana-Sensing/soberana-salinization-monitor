# Monthly land-cover classification

`landcover_monthly.nc` holds the monthly near-real-time land-cover product for the Diattang AOI on
`utm28_30m`. Design, taxonomy, and validation limits are in `docs/CLASSIFICATION.md`. The product
file and this folder's other contents are git-ignored; this README is tracked.

Coverage is 2016-01 to 2025-12, 120 monthly slices, 307 × 354 cells at 30 m. The 2016-01 to
2016-05 slices are nodata because the 24-month causal window has not accumulated the minimum six
usable months. Coverage is partial in 2016-06 (87.3 % of AOI pixels), 2016-07 (94.3 %), and
2016-08 (99.6 %); 2016-09 is the first fully covered month. One histogram gradient-boosting model
was fitted on the 2020 Géo Sénégal OCCSOL labels and the 2020 feature stack, then applied to every
usable month. This makes 2016-2019 a backcast from the 2020 model, not independently fitted
historical maps. The 2015 labels contribute no training rows to this run; they were used for the
transfer check, not the fit. Labels are polygon-derived weak labels with no published acquisition
date, so nothing here is an independently validated accuracy.

| Variable | Meaning |
|---|---|
| `class` | canonical class 1–6, 0 for nodata, with a `code=label` legend |
| `prob_savanna` … `prob_settlement` | one probability raster per class, summing to 1 |
| `confidence` | probability of the assigned class |
| `second_class` | runner-up class code, same legend as `class` |

The six classes are savanna, rain-fed cropland, mudflat, salt flat, watercourse, and settlement.
Labels are bilingual French (English) to match the Géo Sénégal source legend, for example
`3=Vasière (mudflat)`. Probabilities come from `predict_proba` and are not calibrated yet;
`confidence` is not a calibrated probability.

Across 2020-01 to 2025-12, mean confidence is about 0.87–0.89 by month. Example mid-year slices:
2020-06 assigns 54,144 pixels to savanna, 28,645 to rain-fed cropland, 12,147 to mudflat, 10,798
to salt flat, 1,558 to watercourse, and 1,386 to settlement. 2025-06 assigns 60,367, 22,205, 15,249,
7,634, 1,709, and 1,514 in the same order. Settlement stays the weakest class, as in the baseline.

Produced on 2026-12-10 with:

```sh
python scripts/predict_landcover_monthly.py --train-year 2020 --start-year 2016 --end-year 2025
```

`run_metadata.json` records the grid hash, time range, provider, and label reference years. This
2016-2025 series is a temporal backcast from the 2020-trained model, not an independently validated
historical series. The toolkit browser discovers this folder automatically and lists `class` as a
selectable classification beside the Géo Sénégal 2015 and 2020 maps.
