# DOUAOUI2005 — card

**Citation.** Douaoui, A.E.K., Nicolas, H., Walter, C. (2006). Detecting salinity hazards within a semiarid context by means of combining soil and remote-sensing data. *Geoderma* 134, 217–230. doi:10.1016/j.geoderma.2005.10.009. Online 2006-01-20.

**Filename note.** The PDF is `docs/literature/pdf/Douaoui2005.pdf`. The paper is 2006 (accepted 2005). Rename to `DOUAOUI2006.pdf` if you want the filename to match the citation. Text: `docs/literature/txt/Douaoui2005.txt`.

**Study.** Lower Chéliff Plain, northwest Algeria, 40,000 ha, semi-arid, mean rainfall 250 mm. 3,980 topsoil EC samples on a 250 m grid. Remote sensing: SPOT-2 XS, 20 m, acquired July 1997. Field sampling June–July 1997.

**Use it for.**
- Primary source for SI1, SI2, SI3. Table 1, Eqs. (3)–(5):
  - SI1 = √(G·R)
  - SI2 = √(G² + R² + NIR²)
  - SI3 = √(G² + R²)
- Vegetation formulas, Table 1, Eqs. (7)–(11): NDVI, DVI, WDVI = NIR − a·R (Eq. 9), PVI, TSAVI. Soil-line coefficients a, b fitted on bare-soil NIR–R pixels. Section 2.2.
- EC correlations, Table 1 (EC ≥ 0 / EC ≥ 8 dS/m):
  - SI1 0.50 / 0.35
  - SI2 0.44 / 0.33
  - SI3 0.49 / 0.35
  - NDVI 0.00 / 0.01
  - WDVI 0.08 / 0.07
- SI3 was chosen for regression–kriging.

**Key findings for the slide.**
- NDVI was a poor predictor of salinity in this context (its own words).
- Salinity indices (SI) beat vegetation indices.
- Soil-line-corrected indices (WDVI, PVI, TSAVI) beat NDVI, but still weak.
- Indices underestimated high-salinity areas.

**Caveats.**
- SPOT XS has no red-edge or SWIR. The formulas carry over to our sensors with this band mapping: Sentinel-2 G = B03, R = B04, NIR = B08; Landsat mosaic G = B02, R = B03, NIR = B04.
- Only the July 1997 scene. No seasonal test.
- Ground-truth depth is not stated in the excerpt read so far. Check the Methods section.
