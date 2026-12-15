# HAND routing input

`dem_buffer/` will hold a 30 m Copernicus GLO-30 DEM with source acquisitions from 2011–2015,
queried over `data/aoi/diattang_hand_buffer_10km.geojson`. The AOI is buffered by 10 km in
EPSG:32628. This is an initial routing buffer, not a confirmed catchment boundary; compare
HAND inside the original AOI with a larger buffer before treating edge-sensitive values as stable.

Generate the input with:

```sh
python -m soberana_toolkit.openeo.dem_glo30_processing \
  config/datasets/dem_glo30_hand_buffer.yaml --run
```
