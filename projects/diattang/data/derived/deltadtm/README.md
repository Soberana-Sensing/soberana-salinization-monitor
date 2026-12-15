# DeltaDTM

This directory holds the AOI-grid DeltaDTM v1.1 image and its HAND outputs. DeltaDTM was published
in 2024 and has no single acquisition date published. Its source inputs include
Copernicus GLO-30 acquisitions from 2011–2015, ICESat-2 ATL08 observations from 2018-10-14 to
2023-06-22, GEDI L2A observations from 2019-04-18 to 2023-03-16, and ESA WorldCover 2021.

The GEE Community Catalog entry, checked 2026-12-07, uses value 30 as a clipping sentinel. The
configured AOI-grid export retains a `deltadtm_valid` coverage mask. The export config requests
`slope_deg`, Horn on the 30 m projected DEM, nodata at raster edges and wherever its 3×3
neighbourhood touches invalid elevation; the `deltadtm.nc` written on 2026-12-08 predates that
setting and must be regenerated to contain it. The buffered routing input is separate under
`data/interim/hand/deltadtm_buffer/`; HAND is routed on that input, then matched cell for cell to
the `dem_glo30` AOI grid extent. It is not clipped to the AOI polygon, so the layer keeps the full
rectangular grid and cells outside the polygon are still valid. Terrain parameters and the
channel-mask check are in `docs/TERRAIN.md`.

Generate the AOI-sized browser view from the project root with:

```sh
python -m soberana_toolkit.gee.static_image \
  --config config/datasets/deltadtm.yaml
```

The HAND input uses the same asset over the buffered AOI and stays under `data/interim/`:

```sh
python -m soberana_toolkit.gee.static_image \
  --config config/datasets/deltadtm_hand_buffer.yaml
```

`HAND.nc` was regenerated on 2026-12-14 with the corrected toolkit (HAND measured on the
depression-filled surface). The previous file is kept as `HAND.nc.bak-2026-12-14`.

```sh
python -m soberana_toolkit.hydrology.hand \
  data/interim/hand/deltadtm_buffer/deltadtm.nc data/derived/deltadtm/HAND.nc \
  --variable dem --elevation-units m --stream-threshold-km2 0.5 \
  --reference-grid data/derived/dem_glo30/dem.nc --reference-variable dem \
  --grid utm28_30m --overwrite
```
