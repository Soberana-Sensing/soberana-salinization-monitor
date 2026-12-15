# DeltaDTM

This directory holds the AOI-grid DeltaDTM v1.1 image and its HAND outputs. DeltaDTM was published
in 2024 and has no single acquisition date published. Its source inputs include
Copernicus GLO-30 acquisitions from 2011–2015, ICESat-2 ATL08 observations from 2018-10-14 to
2023-06-22, GEDI L2A observations from 2019-04-18 to 2023-03-16, and ESA WorldCover 2021.

The GEE Community Catalog entry, checked 2026-12-07, uses value 30 as a clipping sentinel. The
AOI-grid image retains a `deltadtm_valid` coverage mask. The buffered routing input is separate
under `data/interim/hand/deltadtm_buffer/`; HAND is routed on that input and clipped to the
original AOI grid.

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
