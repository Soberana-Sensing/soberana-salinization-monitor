# PAVLODAR2024 — card

**Citation.** Rakhmanov, D., Šarapatka, B., Alibekova, K., Černohorský, J., Hekera, P., Smanov, Z. (2024). Assessment of agricultural land salinization via soil analysis and remote sensing data: Case study in Pavlodar region, Kazakhstan. *Soil & Water Research* 19(2), 111–121. doi:10.17221/5/2024-SWR

**Files.** PDF: `docs/literature/pdf/Pavlodar2024.pdf` (retrieved 2026-11-23 from agriculturejournals.cz). Text: `docs/literature/txt/PAVLODAR2024.txt`.

**Use it for.**
- Field side: SAR and ESP definitions (Methods, Eqs. 1–2); EC, pH, cation measurements.
- Index table: Table 1, "Calculated spectral indices for soil salinity mapping". Lists SI1–SI4, NDVI, NDSI, SAVI, BI with sources.

**Caveat — do not copy its SI numbering.** Table 1 gives SI1 = √(G²+R²) and SI2 = √(G·R). Douaoui et al. 2006 (the primary source) gives SI1 = √(G·R) and SI3 = √(G²+R²). The notebook follows Douaoui.

**Caveat — NDSI.** Table 1 gives NDSI = (R−NIR)/(R+NIR) citing Khan et al. 2005. The Khan paper is in the folder (`KHAN2005_CARD.md`) and confirms the formula.
