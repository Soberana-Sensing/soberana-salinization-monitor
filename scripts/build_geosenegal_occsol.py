"""Rasterise a GeoSenegal land-cover layer onto the project grid, clipped to the AOI.

Usage: python scripts/build_geosenegal_occsol.py config/datasets/geosenegal_occsol_2015.yaml
"""

import json
import sys
from pathlib import Path

import yaml

from soberana_toolkit.geosenegal.catalogue import read_shapefile, shapefiles
from soberana_toolkit.geosenegal.legend import OCCSOL, bilingual
from soberana_toolkit.geosenegal.rasterise import rasterise_classes
from soberana_toolkit.grid import geojson_bbox, load_grid


def build(config_path: Path) -> Path:
    cfg = yaml.safe_load(config_path.read_text())
    grid = load_grid(cfg["grid"], directory="config/grids")
    aoi_path = Path(cfg["aoi"]["geojson"])
    aoi = json.loads(aoi_path.read_text())

    archive = Path(cfg["source"]["archive"])
    members = shapefiles(archive)
    if len(members) != 1:
        raise ValueError(f"{archive}: expected one shapefile, found {members}")
    gdf = read_shapefile(archive, members[0])

    codes = cfg["processing"]["classes"]
    labels = {code: bilingual(name, OCCSOL) for name, code in codes.items()}
    variable = cfg["output"]["variable"]
    ds = rasterise_classes(
        gdf, grid, geojson_bbox(aoi), column=cfg["processing"]["column"],
        codes=codes, labels=labels, variable=variable,
    )
    ds.attrs = {
        "name": cfg["name"],
        "provider": cfg["source"]["provider"],
        "citation": cfg["source"]["citation"],
        "acquisition_date": cfg["source"]["acquisition_date"],
        "scale": cfg["source"]["scale"],
        "grid": grid.name,
        "aoi_geojson": str(aoi_path),
    }

    out = Path(cfg["output"]["dir"])
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"{variable}.nc"
    ds.to_netcdf(target)
    (out / "run_metadata.json").write_text(
        json.dumps({**ds.attrs, "source_member": members[0], "classes": codes}, indent=2,
                   ensure_ascii=False)
    )
    return target


if __name__ == "__main__":
    print(build(Path(sys.argv[1])))
