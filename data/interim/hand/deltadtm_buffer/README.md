# DeltaDTM HAND input

This directory will hold the static DeltaDTM v1.1 image over the 10 km buffered AOI, for HAND
routing. DeltaDTM was published in 2024 and has no single acquisition date published. Its source
inputs include Copernicus GLO-30 acquisitions from 2011–2015, ICESat-2 ATL08 observations from
2018-10-14 to 2023-06-22, GEDI L2A observations from 2019-04-18 to 2023-03-16, and ESA WorldCover
2021.

Generate the buffered input with:

```sh
python -m soberana_toolkit.gee.static_image \
  --config config/datasets/deltadtm_hand_buffer.yaml
```
