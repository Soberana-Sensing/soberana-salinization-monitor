# KHAN2005 — card

**Citation.** Khan, N.M., Rastoskuev, V.V., Sato, Y., Shiozawa, S. (2005). Assessment of hydrosaline land degradation by using a simple approach of remote sensing indicators. *Agricultural Water Management* 77, 96–109. doi:10.1016/j.agwat.2004.09.038.

**Files.** PDF: `docs/literature/pdf/Khan2005.pdf`. Text: `docs/literature/txt/Khan2005.txt`.

**Study.** Indus basin, Pakistan. IRS-1B LISS-II imagery. Waterlogging and salinity. Supervised and unsupervised classification using PCA and salinity indices.

**Use it for.**
- Source for NDSI, Eq. (2): NDSI = (B3 − B4)/(B3 + B4). With IRS bands, B3 = red, B4 = NIR, so NDSI = (R − NIR)/(R + NIR).
- Source for SI, Eq. (1): SI = √(B1·B3). B1 = green, B3 = red, so SI = √(G·R). Same as Douaoui SI1.
- BI, Eq. (6): BI = √(B3² + B4²) = √(R² + NIR²).
- NDVI, Eq. (4): NDVI = (B4 − B3)/(B3 + B4) = (NIR − R)/(NIR + R).
- Seasonality: the best window for salt-affected soil with NDVI/NDSI was **March** (dry season, Fig. 5b, Table 2). Other dates tested: April, June, October, November, December.

**Why it matters for us.** This paper points to a dry-season window, and it is the second source for NDSI in our notebook. Our monthly-median series should be read against this result. Salt signal is strongest when vegetation is lowest.

**Caveats.**
- NDSI and NDVI are equal in absolute value for the salt class, which is why the paper treats them as interchangeable. Keep both in the table, but don't read them as independent evidence.
- IRS-1B band numbers do not map directly to Sentinel-2 or Landsat. The B3/B4 role mapping is the point to check when we port the formula.
