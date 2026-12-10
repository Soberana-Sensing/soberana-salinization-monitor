# Monthly salinity spectral-rule classes

`class.nc` contains a separate categorical proxy layer from the six-class
`landcover_monthly` product. The output applies Abdikerimova et al.'s spectral thresholds to each
monthly Sentinel-2 composite from 2016-01 through 2025-12. The article itself formed summer
composites for 2020-2025 (June 15 to September 15); this monthly application is an adaptation for
the browser, not a replication of the paper's annual protocol.

| Code | Class | Rule |
|---:|---|---|
| 1 | NORMA | NDVI >= 0.30, BSI < 0, NDMI >= -0.05 |
| 2 | SALINE | NDVI < 0.15, BSI > 0.20, NDMI < -0.10 |
| 3 | SAND | NDVI < 0.15, 0 <= BSI <= 0.20, NDMI < 0 |
| 0 | UNKNOWN/nodata | no rule matches, or an input index is not finite |

The paper calls SAND NDVI "very low" but does not state a separate threshold. It discusses both
SALINE and SAND in the NDVI < 0.15 region; the implementation uses that as the SAND cutoff too.
Threshold source: Abdikerimova et al. (2026), *IEEE Access* 14, 42465-42484,
published 2026-02-02, doi:10.1109/ACCESS.2026.3659988, CC BY 4.0.

The rules identify spectral proxies, not measured soil salinity or EC/ECe, and output no
probabilities. The paper's Kazakhstan accuracy results are not validation for Diattang. The AOI
has no independent EC/ECe or photo-interpreted salinity sample for validating these classes.

Generate from the project root after the monthly Sentinel-2 index rasters for 2016-01 to 2025-12
exist:

```sh
python scripts/build_salinity_spectral_rules.py
```

The toolkit browser discovers `class` through its `code=label` legend and offers this as a separate
classification beside the Géo Sénégal reference maps (2015 and 2020, acquisition date not
published) and the model-based land-cover classes (2016-01 to 2025-12).
