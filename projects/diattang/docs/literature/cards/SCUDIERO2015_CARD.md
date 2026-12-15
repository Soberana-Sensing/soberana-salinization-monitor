# SCUDIERO2015 — card

**Citation.** Scudiero, E., Skaggs, T.H., Corwin, D.L. (2015). Regional-scale soil salinity assessment using Landsat ETM+ canopy reflectance. *Remote Sensing of Environment* 169, 335–343. doi:10.1016/j.rse.2015.08.026

**Files.** PDF: `docs/literature/pdf/Scudiero2015.pdf` (retrieved 2026-11-23 from ars.usda.gov). Text: `docs/literature/txt/SCUDIERO2015.txt`.

**Study.** Western San Joaquin Valley, California. Landsat 7 ETM+ canopy reflectance 2007–2013, 22 fields (542 ha) with ground-truth EC_e (0–35 dS/m).

**Use it for.**
- The CRSI definition: Eq. (1), Section 3.1.
- Multi-year maximum method: yearly mean CRSI, then per-pixel max over years. Section 3.1.
- Salinity models: Eq. (3) CRSI-only (R² 0.564); Eq. (7) CRSI + crop/fallow + rain + min temperature (R² 0.732, LOFO CV R² 0.611). Section 3.4.
- Salinity class limits (non-saline 0–2 through extremely saline >16 dS/m). Introduction.

**Key numbers.** CRSI beat NDVI and EVI for ECe > 1 dS/m (Section 3.1). Pixel size 30 m.

**Caveats.** Landsat 7 data, 2007–2013. Model coefficients are regional and not transferable to Senegal without recalibration. Needs ground EC for any calibration.
