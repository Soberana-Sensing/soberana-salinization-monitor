# Land-cover classification

Status: the six-class monthly land-cover baseline and a separate three-class salinity-proxy rule
layer exist. The proxy layer uses Sentinel-2 monthly indices from 2016-01 to 2025-12; the trained
land-cover baseline uses Géo Sénégal reference years 2015 and 2020.

## Product

A monthly land-cover map on the fixed `utm28_30m` grid (EPSG:32628, 30 m, 354 × 307 cells), with a
hard class and per-class model scores. The current M1 `predict_proba` values and confidence are not
calibrated. The product is recomputed when a new monthly composite lands, and the saved scores are
inputs to later salinity and vegetation-stress models.

The target is land cover, not crop condition. Monthly water and vegetation dynamics enter as
features; the class itself is expected to change slowly.

## Inputs

| Input | Dates | Use |
|---|---|---|
| `s2_l2a_monthly` indices, 15 layers | 2016-01 to 2025-12, 120 months | spectral and seasonal features |
| `s2_l2a_monthly/n_valid`, `n_images` | 2016-01 to 2025-12 | observation quality |
| `s1_grd_monthly` ascending sigma0, VV/VH/diff/ratio | 2016-01 to 2025-12, 120 months | structure and moisture features |
| `dem_glo30/dem`, `slope_deg`, `HAND` | source acquisitions 2011–2015 | static terrain features |
| `deltadtm/deltadtm`, `HAND` | published 2024, no single acquisition date | static elevation and drainage features |
| `geosenegal_occsol_2015` | reference year 2015, no acquisition date published | weak training labels |
| `geosenegal_occsol_2020` | reference year 2020, no acquisition date published | weak training labels |
| `dynamic_world` class probabilities | 2016-01 to 2025-12, 120 months | optional ablation feature, never a headline input |

Sentinel-1: the AOI has no descending acquisitions. The descending outputs are entirely nodata; the
ascending outputs have valid sigma0 at every pixel in every month, with 1 to 3 ascending passes per
pixel per month. Classification uses the ascending series only.

## Labels and their limits

The Géo Sénégal OCCSOL polygons are the only reference labels. They are a 12-class vector product
rasterised to 30 m, not a 30 m observation, and their class scale is not published.

Only six classes have usable support in the AOI:

| Canonical code | Class | 2015 pixels | 2020 pixels |
|---|---|---|---|
| 1 | Savanna | 57,902 | 57,682 |
| 2 | Rain-fed cropland | 25,605 | 25,615 |
| 3 | Mudflat | 13,834 | 12,119 |
| 4 | Salt flat | 9,067 | 10,741 |
| 5 | Watercourse | 1,490 | 1,490 |
| 6 | Settlement | 745 | 1,024 |

Forest has 35 pixels in 2015 and 7 in 2020, so it is excluded. Mangrove, floodplain, bare soil,
pond, and quarry do not occur in the labelled AOI, so they cannot be learned and are excluded rather
than merged into a neighbouring class. The 2015 and 2020 maps agree on about 97 % of overlapping
cells because they derive from the same polygon source; the difference is mostly mudflat becoming
salt flat.

Consequences:

- The labels are weak supervision, not ground truth. The 2015 and 2020 maps are near-duplicates, so
  agreement between them is a consistency check, not an accuracy estimate.
- The classification is only valid for the six classes above. `docs/DATA.md` must stop calling the
  Géo Sénégal layers validation-only once they feed the classifier, and an independent validation
  sample becomes mandatory before any accuracy is reported.
- The 2015 labels have no same-year optical composite because the cube starts in 2016-01. They can
  be paired with 2016 features as auxiliary training data, with the one-year mismatch recorded.

## Taxonomy v1

Defined in `soberana_toolkit.classification.taxonomy.TAXONOMY_V1`.

| Source code | Géo Sénégal class | English | Canonical code |
|---|---|---|---|
| 1 | Savane | savanna | 1 |
| 3 | Culture pluviale | rain-fed cropland | 2 |
| 6 | Vasière | mudflat | 3 |
| 7 | Tanne | salt flat | 4 |
| 4 | Cours d'eau | watercourse | 5 |
| 8 | Localité | settlement | 6 |
| 2, 5, 9, 10, 11, 12 | Forêt, Mangrove, Plaine inondable, Sol nu, Mare, Carrière | forest, mangrove, floodplain, bare soil, pond, quarry / mine | 0 (excluded) |

Code 0 is nodata or unmapped. It is excluded from training and scoring. Each class carries both a
French display label and an English one; legends and long names are written as
`Savane (savanna)` so the product reads the same way as the source maps.

## Model ladder

M0 is the comparison floor: majority class, Dynamic World argmax, and SCL hard class. The toolkit
comparison utility scores all of them with the same confusion matrix and per-class metrics.

M1 is the baseline model: per-pixel gradient-boosted trees on Sentinel-2 indices, ascending
Sentinel-1 sigma0, terrain, and quality features. Dynamic World is an optional flag. The headline M1
run excludes Dynamic World so that the Dynamic World baseline stays independent; an M1+DW ablation
reports whether it adds value.

M2 is a temporal sequence model over monthly features. It must beat M1 on spatial cross-validation
before it is adopted.

M3 is self-supervised pretraining on the unlabeled 2016-01 to 2025-12 series, fine-tuned on the
reference labels. It is research, behind an optional dependency, and does not block M1.

### Features and the trailing window

Training uses every eligible month from 2016-01 to 2025-12, not a 24-month subset. Each training
sample is one pixel-month, and its feature vector aggregates a trailing window ending at that month:

- window: 24 months, requiring at least 6 usable months
- per index: mean, minimum, and maximum over the window
- same-month multi-year climatology and annual/semi-annual harmonics (next addition)
- static terrain and distance-to-channel features
- `n_valid`, month-of-year, and optional Dynamic World probabilities

The trailing window is causal: a prediction for month M only uses months up to and including M.
For 2016-01 to 2017-12 the window is partial; those samples are still usable when the minimum
observation count is met. At inference, month M uses the same 24-month window, so the feature
definition is identical in training and production.

## Evaluation

1. Spatial block cross-validation, with blocks of about 1 km, so nearby polygon labels cannot leak
   into the test fold.
2. Temporal transfer 2015→2020 and 2020→2015 as a consistency check only.
3. An independent stratified sample of 300–500 points, photo-interpreted once and held out
   permanently. Report overall accuracy, macro F1, per-class IoU, the confusion matrix, and
   calibration error. This is the only number that may be published as accuracy.
4. Class weights or balanced sampling for mudflat, salt flat, settlement, and watercourse.
5. Calibration on a held-out fold, so `confidence` means what it says.

## First baseline (2026-12-10)

Inputs: Géo Sénégal 2020 labels, 62 features from the 24-month window ending in each month of 2020,
652,032 pixel-month rows sampled at half the labelled pixels. Model: histogram gradient boosting,
balanced class weights, 200 iterations. Validation: 1 km spatial blocks, 5 folds.

| Metric | M0 majority | M1 gradient boosting |
|---|---|---|
| Accuracy | 0.535 | 0.831 |
| Cohen's kappa | 0.000 | 0.738 |
| Macro F1 | 0.116 | 0.687 |

Per class, F1 is 0.912 for savanna, 0.777 for rain-fed cropland, 0.727 for mudflat, 0.720 for salt
flat, 0.722 for watercourse, and 0.262 for settlement. Settlement is the weak class: 1,024 labelled
pixels, only 0.9 % of the AOI.

These numbers are an in-year score against weak labels. The 2020 map trained and tested on itself,
so 0.831 says the features separate the labelled polygons, not that the product is 83 % accurate.
The independent sample and the 2015→2020 transfer are still required.

Reproduce with:

```sh
python scripts/build_landcover_features.py --year 2020
python scripts/run_landcover_baseline.py --year 2020 --pixel-fraction 0.5
```

## Temporal transfer (2026-12-10)

Direction matters, and so does the feature year. The 2015 labels have no same-year composite, so
both 2015 runs use the 2016 feature stack.

| Training labels | Training features | Test | Accuracy | Kappa | Macro F1 |
|---|---|---|---|---|---|
| 2020 | 2020 | 2020 labels (spatial CV) | 0.831 | 0.738 | 0.687 |
| 2015 | 2016 | 2020 labels, 2020 features | 0.808 | 0.711 | 0.746 |
| 2020 | 2020 | 2015 labels, 2016 features | 0.709 | 0.549 | 0.514 |

Training on the older labels and predicting 2020 is the more useful direction and it holds up:
mudflat F1 0.725, salt flat 0.713, watercourse 0.734, settlement 0.664. The reverse direction loses
salt flat (recall 0.871 but precision 0.445) and settlement (F1 0.162). Two causes mix here: the
2016 feature year is a coarser match for 2015 labels, and the 2020 model carries the 2020 class
priors (mudflat 71,940 vs 83,148 labelled pixels in 2015).

This is still agreement between two weak label sets, not accuracy. It does say the feature set
generalises across five years without collapsing, which is what the monthly product needs.

Reproduce with:

```sh
python scripts/run_landcover_transfer.py --train-year 2015 --test-year 2020 --pixel-fraction 0.5
python scripts/run_landcover_transfer.py \
  --train-year 2020 --train-features data/interim/classification/features_2020.nc \
  --test-year 2015 --test-features data/interim/classification/features_2016.nc \
  --pixel-fraction 0.5 --out data/interim/classification/transfer_2020_to_2015.json
```

## Viewing the product

The toolkit browser reads every dataset directory under `data/derived/`, so `landcover_monthly`
shows up with no project-side code. Run it from `projects/diattang/`:

```sh
PYTHONPATH=../../../soberana-toolkit/src \
  python -m streamlit run ../../../soberana-toolkit/src/soberana_toolkit/serve/app.py
```

`class` carries a `code=label` legend, which makes it a selectable classification beside the
Géo Sénégal 2015 and 2020 maps. That gives monthly class area, per-class time series, and
class-conditional statistics against the S2 indices or S1 backscatter. `prob_*` and `confidence`
are ordinary rasters: plot them, difference them between months, or read them by reference class to
see where the model is unsure.

## Monthly output (2026-12-10)

`scripts/predict_landcover_monthly.py` fits one model on the 2020 labels and the full 2020 feature
stack, then writes 120 monthly slices, 2016-01 to 2025-12, into
`data/derived/landcover_monthly/landcover_monthly.nc`. The fitted model and its feature list are
saved to `data/models/landcover/landcover_2020.joblib` and `.json`. Attributes carry
`model_version`, `taxonomy_version`, `training_label_years`, `feature_window_months`, `grid`, and
`code_version`; the companion `run_metadata.json` carries the grid hash and label reference years.
The 2016-01 to 2016-05 slices are nodata: the 24-month window has fewer than six usable months at
the start of the cube. Coverage is partial in 2016-06 (87.3 % of AOI pixels), 2016-07 (94.3 %), and
2016-08 (99.6 %); 2016-09 is the first fully covered month. 2016-2019 are backcast from the
2020-trained model, not separate historical fits. The reverse transfer check (train 2020, test
2015) scored 0.514 macro F1 against weak labels, so the early-series classes need extra caution.

For 2020-01 to 2025-12, mean confidence is 0.87–0.89 by month. Mid-year 2020-06 assigns 50 %
savanna, 26 % rain-fed cropland, 11 % mudflat, 10 % salt flat, 1.4 % watercourse, and 1.3 %
settlement. By 2025-06 savanna is 56 %,
cropland 20 %, mudflat 14 %, salt flat 7 %, with both small classes barely moved. Those are model
outputs, not observations; nothing has tested them against field data.

## Abdikerimova 2026 salinity-proxy rule layer

The paper “A Hybrid Spatio-Temporal Model for Probabilistic Mapping of Soil Salinity in Arid
Regions” (*IEEE Access*, published 2026-02-02, doi:10.1109/ACCESS.2026.3659988) generates proxy
labels pixel by pixel from NDVI, BSI and NDMI. The toolkit now provides the reusable
`abdikerimova2026_spectral_classes()` function; the project wrapper writes
`data/derived/salinity_spectral_rules/class.nc`. The browser discovers its `class` variable as a
separate categorical layer beside the six-class land-cover product.

| Code | Class | Pixelwise rule |
|---:|---|---|
| 1 | NORMA | NDVI >= 0.30, BSI < 0, NDMI >= -0.05 |
| 2 | SALINE | NDVI < 0.15, BSI > 0.20, NDMI < -0.10 |
| 3 | SAND | NDVI < 0.15, 0 <= BSI <= 0.20, NDMI < 0 |
| 0 | UNKNOWN/nodata | no rule matches, or any of the three inputs is non-finite |

The paper says SAND has “very low NDVI” without a separate numeric cutoff; elsewhere it groups
SALINE and SAND below NDVI 0.15. This implementation uses 0.15 for SAND and records that choice as
an operational interpretation. `BSI` and `NDMI` use the project formulas in
`config/datasets/s2_l2a_monthly.yaml`: normalized bare-soil difference and normalized NIR–SWIR
moisture difference.

The paper built annual summer composites for 2020–2025 (June 15 to September 15), and generated
proxy labels from them. The Diattang layer instead applies the same threshold rules to each monthly
composite from 2016-01 to 2025-12, as requested for the browser. This exposes seasonal changes and
is a method adaptation, not a replication of the paper's annual summer protocol.

These are deterministic hard classes, not model probabilities. They mean “matches this spectral
rule,” not confirmed salinity, soil EC/ECe, or calibrated risk. Unknown pixels are left unclassified
rather than forced into one of the three classes.

Rebuild the monthly layer from the project root:

```sh
python scripts/build_salinity_spectral_rules.py
```

The paper's complete hybrid model combines latent Gaussian-mixture regimes, a
histogram-gradient-boosting classifier, and isotonic calibration. The project already has
Sentinel-2 indices and climate/terrain covariates for 2016-01 to 2025-12, so the feature pipeline is
technically feasible. It is not scientifically supportable as a local salinity model yet: Diattang
has no independent EC/ECe labels or locally interpreted salinity sample, and the paper's threshold
labels would make a trained model learn the thresholds it is evaluated against. The Kazakhstan
study's reported validation is not transferable evidence for the Lower Casamance coast.

## Time-resolved risk evidence

The project writes `data/derived/salinity_temporal_evidence/evidence.nc` from the rule classes and
CRSI, both monthly from 2016-01 to 2025-12:

- `saline_frequency_24m`: fraction of monthly composites with finite NDVI, BSI and NDMI that meet
  the SALINE rule in the causal 24-month window ending at each month. It requires at least 18 valid
  index months; valid composites matching no class count as non-SALINE.
- `crsi_mean_24m`: CRSI mean over the matching causal window, requiring at least 18 finite values.

The first full 24-month window ends in 2017-12; earlier output steps are nodata. The frequency is
rule recurrence, not a probability. It can be selected in the toolkit browser's weighted risk
builder with **Selected date**, which extracts the rolling window ending at the sidebar month. A
static HAND layer may be added as susceptibility, but the weights are still analyst choices and the
result remains an exploratory index.

CRSI has supporting evidence, but its temporal reducer matters. Scudiero et al. (2015) used
Landsat 7 canopy reflectance from 2007–2013 and measured ECₑ over 22 Western San Joaquin Valley
fields. They first averaged CRSI annually, then took the per-pixel maximum across years; the
multi-year maximum CRSI correlated negatively with salinity (`r = -0.751`). Their CRSI-only
leave-one-field-out validation had `R² = 0.483`; adding crop type, rainfall and minimum temperature
raised validation `R²` to 0.611. This supports a multi-year maximum as a persistent-signal summary,
not a calibrated transfer to Senegal.

The current browser formula `-max_rolling_2year_integral(CRSI)` is related but not identical: it
takes the maximum AUC over rolling two-year windows for the 2016-01 to 2025-12 series, then
inverts it. Keep it as a long-term baseline component. It does not show how risk evolves month by
month, and the maximum window is not necessarily the most recent window. Use the new
`saline_frequency_24m` and selected-date reducer for a recent, interpretable screen; do not call
either output a measured or calibrated salinity risk.

For a true risk model, obtain independent local ECₐ/ECₑ samples with sampling dates, then validate
spatially and temporally before fitting weights or calibrating probabilities. The ERA5-Land
rasters for 2016-01 to 2025-12 are upsampled from coarse native cells to the 30 m grid and are
visualization-only; use native-scale climate summaries or a validated coarser-grid design rather
than treating them as 30 m predictors. The paper's precipitation/evaporation ratio direction also
needs checking against ERA5 evaporation sign conventions before reusing that feature.

## Near-real-time pipeline

1. A new monthly composite for month M is written.
2. The feature builder assembles the 24-month window ending at M on `utm28_30m`.
3. The saved model predicts class probabilities.
4. The writer appends month M to `data/derived/landcover_monthly/landcover_monthly.nc` with
   `model_version`, `taxonomy_version`, `training_label_years`, `feature_window_months`, and
   `code_version` attributes.
5. A monitor records per-class area, mean confidence, and change rate against month M-1.

Retraining is event-driven, not monthly: new labels, a taxonomy change, or sustained drift in class
area or confidence. Monthly retraining on pseudo-labels is not allowed because it would make the
product unauditable.

Low-confidence and changed pixels form the active-learning queue. They are candidates for the
independent validation sample and for future label additions.

## Output contract

`data/derived/landcover_monthly/landcover_monthly.nc`:

| Variable | Dims | Meaning |
|---|---|---|
| `class` | `t, y, x` | canonical class code, 1–6, 0 for nodata |
| `prob_<key>` | `t, y, x` | one variable per class key, e.g. `prob_mudflat` |
| `confidence` | `t, y, x` | raw `predict_proba` score of the assigned class; not calibrated |
| `second_class` | `t, y, x` | second most likely canonical code |

Class names come from the `legend` attribute (`1=Savane (savanna);...`) on `class`, which is the
attribute the toolkit browser reads to build class swatches. Labels are bilingual French (English),
matching the Géo Sénégal source legends; variable names use the English canonical keys
(`prob_savanna` etc.). `second_class` deliberately carries no legend: it uses the same codes, and a
second legend would make the browser offer two identical class sources. Probabilities are raw
`predict_proba` values for now; calibration is still open, so `confidence` is not yet a calibrated
probability. The separate Abdikerimova spectral-rule layer has hard classes only and no
probabilities.

A per-pixel table (class, probabilities, indices, terrain) is written separately for downstream
salinity and stress models so they do not re-derive features.

## Toolkit boundary

The toolkit owns the mechanics: taxonomy, label mapping, feature builder, model fit/save/load,
chunked prediction, comparison metrics, and evaluation. The project owns the taxonomy policy, label
role, feature selection, and publication. Candidate layout:

```
src/soberana_toolkit/classification/
  taxonomy.py
  compare.py
  labels.py
  features.py
  model.py
  predict.py
  evaluate.py
```

Implemented now: `taxonomy.py`, `compare.py`, `labels.py`, `features.py`, `model.py`. The monthly
prediction and output writer still live in the project (`scripts/predict_landcover_monthly.py`) and
move into `predict.py` once the output contract stops changing.
