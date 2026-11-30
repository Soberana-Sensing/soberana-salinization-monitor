# SUI2025 — card

**Citation.** Sui et al. (2025). Soil salinity mapping by fusing multi-temporal Landsat-8 images with environmental covariates, western Jilin Province, China, 2014–2023. Journal and full author list: confirm from PDF first page.

**Files.** PDF: `docs/literature/pdf/Sui2025.pdf`. Text: `docs/literature/txt/Sui2025.txt`.

**Use it for.**
- The closest method to our time-series goal: multi-temporal Landsat-8, 2014–2023, fused into a stack for mapping.
- Image selection: 80 Landsat-8 scenes from April–May bare-soil periods, to minimise vegetation cover (Section 2.2.2).
- Band set: six OLI bands, band 1 (coastal) excluded. Matches our Landsat bands B02–B06 mapping.
- Soil EC is measured in suspension and used as the salinity target.

**Caveats.** Bare-soil season selection matters. It is the opposite of our monthly-median approach. Relevant for the seasonality question: for salinity, pick dry-season or bare-soil windows, not full-year medians.
