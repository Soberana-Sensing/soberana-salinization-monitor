# ABDIKERIMOVA2026 — card

**Citation.** Abdikerimova, G., Khamitova, D., Yussupova, G., Akhmetova, Z., Azhibekova, Z., Yessenova, M., Uzakkyzy, N., Tynykyulova, A., and Bayegizova, A. (2026). “A Hybrid Spatio-Temporal Model for Probabilistic Mapping of Soil Salinity in Arid Regions.” *IEEE Access*, 14, 42465–42484. Published 2026-02-02. doi:10.1109/ACCESS.2026.3659988. CC BY 4.0.

**Files.** PDF: `docs/literature/pdf/Abdikerimova2026.pdf`. Text: `docs/literature/txt/ABDIKERIMOVA2026.txt`.

**Method.** Sentinel-2 and ERA5-Land samples for 2020–2025 use summer composites (June 15 to
September 15), terrain and distance-to-water context, and spectral/hydroclimate interactions.
The SALINE proxy rule is NDVI < 0.15, BSI > 0.20, NDMI < -0.10. SAND uses low NDVI, BSI in
[0, 0.20], and negative NDMI; the paper does not state a separate numeric SAND NDVI cutoff, though
it describes both SALINE and SAND as concentrated below NDVI 0.15. NORMA is NDVI >= 0.30,
BSI < 0, NDMI >= -0.05. Other pixels are UNKNOWN.

The paper then fits a hybrid model: Gaussian-mixture regime probabilities appended to predictors
for a histogram-gradient-boosting classifier, followed by isotonic calibration. Validation
includes 2020–2023 to 2024–2025 temporal holdout, spatial AOI splits and an external Kazakhstan
sample. The article reports different external sample counts in different sections (111, 112 and
18 points/AOIs), so the sampling description needs caution.

**Use it for.**
- A deterministic, interpretable salinity-proxy layer from NDVI, BSI and NDMI.
- Feature-engineering ideas and a possible future model architecture if independent local labels
  become available.
- A reminder to keep proxy-class validation distinct from physical EC/ECe measurement.

**Limits for Diattang.** The paper's study domain is arid Kazakhstan and adjacent drylands, not
coastal Lower Casamance. Its classes are rule-generated proxy labels, not measured soil salinity.
The reported classifier scores do not transfer as evidence of accuracy for Diattang. The local
monthly application from 2016-01 to 2025-12 is not the paper's summer composite protocol.
