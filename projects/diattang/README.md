# Diattang salinization monitor

This project owns its configuration, AOI, data, scripts, documentation, and
models under `projects/diattang/`. Run project commands from this directory.

## Inputs and dates

- Sentinel-2 monthly median composites and Sentinel-1 ascending monthly
  composites cover 2016-01-01 to 2025-12-01.
- CHIRPS and ERA5-Land monthly outputs cover 2016-01-01 to 2025-12-01.
  Their native grids are coarse and must not be treated as 30 m observations.
- HAND inputs use Copernicus GLO-30 elevations from 2011 to 2015 or the
  deltaDTM product published in 2024, with no single acquisition date.
- Géo Sénégal reference maps use 2015 and 2020 reference years; no acquisition
  date is published. They are weak land-cover labels, not salinity observations.

The current configured monthly window ends in 2025-12-01. Refresh source data
through the latest complete month as new months are published.

## Environment

Create the project environment and install dependencies from this directory:

```sh
python3 -m venv diattang-venv
diattang-venv/bin/pip install -r requirements.txt
diattang-venv/bin/pip install -e ../../../soberana-toolkit
```

The editable Toolkit install supplies shared grid and classification helpers.

## Browser

From this directory, run the shared Toolkit browser against Diattang products:

```sh
PYTHONPATH=../../../soberana-toolkit/src \
  diattang-venv/bin/python -m streamlit run \
  ../../../soberana-toolkit/src/soberana_toolkit/serve/app.py
```
