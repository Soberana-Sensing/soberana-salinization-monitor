"""Build monthly Abdikerimova-style salinity proxy classes from S2 indices.

Usage: python scripts/build_salinity_spectral_rules.py
"""

import argparse
from datetime import UTC, datetime
from pathlib import Path

import rioxarray  # noqa: F401
import xarray as xr
from soberana_toolkit.classification.spectral_rules import (
    REFERENCE,
    abdikerimova2026_spectral_classes,
)
from soberana_toolkit.grid import load_grid
from soberana_toolkit.products import check_grid, write_product

INDEX_NAMES = ("NDVI", "BSI", "NDMI")


def build(derived: Path, output: Path, *, grid_name: str, aoi: Path) -> Path:
    arrays = {}
    source_paths = {}
    for name in INDEX_NAMES:
        path = derived / "s2_l2a_monthly" / f"{name}.nc"
        with xr.open_dataset(path, decode_coords="all") as dataset:
            if name not in dataset.data_vars:
                raise KeyError(f"{path}: missing {name!r}")
            arrays[name] = dataset[name].load()
            source_paths[name] = str(path)

    grid = load_grid(grid_name, directory=Path("config/grids"))
    crs = arrays["NDVI"].rio.crs
    check_grid(arrays["NDVI"], grid, source_paths["NDVI"])

    classes = abdikerimova2026_spectral_classes(
        arrays["NDVI"], arrays["BSI"], arrays["NDMI"]
    )
    times = classes["t"].values.astype("datetime64[D]")
    window = f"{times.min()} to {times.max()} (monthly)"
    classes.attrs.update(
        {
            "grid": grid.name,
            "source_window": window,
            "source_indices": ", ".join(INDEX_NAMES),
            "method": REFERENCE,
            "interpretation": "monthly threshold proxy classes; not measured EC/ECe",
        }
    )
    product = classes.to_dataset().rio.write_crs(crs, grid_mapping_name="crs")
    product.attrs.update(
        {
            "name": "salinity_spectral_rules",
            "title": "Monthly salinity proxy classes from spectral thresholds",
            "grid": grid.name,
            "grid_sha256": grid.sha256(),
            "source_window": window,
            "method": REFERENCE,
            "description": (
                "Deterministic NORMA, SALINE and SAND proxy classes from monthly NDVI, BSI and "
                "NDMI. Code 0 is nodata or no rule matched. Not calibrated to soil EC/ECe."
            ),
            "generated_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        }
    )

    metadata = {
        "name": "salinity_spectral_rules",
        "provider": "Soberana Sensing, derived from Copernicus Sentinel-2 monthly indices via openEO",
        "citation": REFERENCE,
        "publication_date": "2026-02-02",
        "grid": grid.name,
        "crs": grid.crs_label,
        "resolution": grid.resolution,
        "aoi_geojson": str(aoi),
        "time_start": str(times.min()),
        "time_end": str(times.max()),
        "source_window": window,
        "source_indices": source_paths,
        "classes": classes.attrs["legend"],
        "rules": classes.attrs["rules"],
        "unclassified_code": 0,
        "training": "none; deterministic pixel-wise thresholds",
        "validation": "not independently validated; proxy class, not measured EC/ECe",
        "generated_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "outputs": [str(output)],
    }
    return write_product(
        product,
        output,
        metadata,
        encoding={
            "class": {
                "zlib": True,
                "complevel": 4,
                "dtype": "int16",
                "grid_mapping": "crs",
            }
        },
    )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--derived", type=Path, default=Path("data/derived"))
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("data/derived/salinity_spectral_rules/class.nc"),
    )
    parser.add_argument("--grid", default="utm28_30m")
    parser.add_argument("--aoi", type=Path, default=Path("data/aoi/diattang.geojson"))
    args = parser.parse_args(argv)
    output = build(args.derived, args.out, grid_name=args.grid, aoi=args.aoi)
    print(f"wrote {output}")


if __name__ == "__main__":
    main()
