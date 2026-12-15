# Salinity temporal evidence

`evidence.nc` contains two monthly trailing-window components from Sentinel-2 and the rule map,
both dated 2016-01 to 2025-12. The complete window is 24 months and requires at least 18 valid
observations; the first complete window ends 2017-12.

| Variable | Meaning |
|---|---|
| `saline_frequency_24m` | Share of monthly composites with finite NDVI, BSI and NDMI that satisfy the SALINE rule over the trailing 24 months. Unmatched rules count as non-SALINE. |
| `crsi_mean_24m` | Mean CRSI over the same causal 24-month window. |

These are screening components, not probabilities. SALINE frequency measures recurrence of the
Abdikerimova spectral proxy rule, not observed salinity; months with missing index inputs are
excluded, while valid composites that match no rule count as non-SALINE. CRSI is inversely related
to salinity in the California study of Scudiero et al. (2015), but that relationship is not
calibrated for Diattang. The frequency and CRSI also partly reuse the same optical signal, so
combining them can double-count spectral evidence.

Build from the project root after `salinity_spectral_rules/class.nc` has been generated:

```sh
python scripts/build_salinity_risk_evidence.py
```

In the toolkit browser's **Risk map · weighted layers**, select a temporal evidence variable and
choose **Selected date** to use the trailing window ending at that sidebar month. It can be
combined with static HAND as a transparent screening overlay. The weights remain analyst choices;
the output is not calibrated risk.
