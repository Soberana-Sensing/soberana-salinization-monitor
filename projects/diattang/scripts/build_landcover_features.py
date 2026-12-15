"""Build a cached land-cover feature stack for one target year.

Usage: python scripts/build_landcover_features.py --year 2020
"""

import argparse
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import rioxarray  # noqa: F401
import xarray as xr
import yaml

from soberana_toolkit.classification.features import WindowSpec, trailing_features


def build(year: int, config_path: Path, derived: Path, output: Path) -> Path:
    config = yaml.safe_load(config_path.read_text())
    spec = WindowSpec(
        months=int(config["features"]["window_months"]),
        min_months=int(config["features"]["min_window_months"]),
        statistics=tuple(config["features"].get("statistics", ("mean", "min", "max"))),
    )
    months = _months_in_year(year)
    pieces = []

    for group, directory in (("s2", "s2_l2a_monthly"), ("s1_ascending", "s1_grd_monthly")):
        for name in config["features"].get(group, []):
            path = derived / directory / f"{name}.nc"
            with xr.open_dataset(path, decode_coords="all") as dataset:
                data = dataset[name].load()
            pieces.append(trailing_features(data, spec, months=months))
            print(f"{path}: {spec.statistics}", flush=True)

    base = pieces[0]
    for piece in pieces[1:]:
        base = base.merge(piece)

    times = base["t"].values
    for entry in config["features"].get("static", []):
        path = derived / f"{entry}.nc"
        feature_name = entry.replace("/", "_")
        variable = entry.rsplit("/", 1)[-1]
        with xr.open_dataset(path, decode_coords="all") as dataset:
            if variable not in dataset.data_vars:
                spatial = [
                    name
                    for name, value in dataset.data_vars.items()
                    if "x" in value.dims and "y" in value.dims
                ]
                if not spatial:
                    raise KeyError(f"{path}: no spatial variable")
                variable = spatial[0]
            values = np.asarray(dataset[variable].values, dtype=np.float32)
            static_x = dataset["x"].values
            static_y = dataset["y"].values
        if not np.array_equal(static_x, base["x"].values) or not np.array_equal(
            static_y, base["y"].values
        ):
            raise ValueError(f"{path}: coordinates do not match the monthly stack")
        base[feature_name] = (
            ("t", "y", "x"),
            np.broadcast_to(values, (times.size, *values.shape)).copy(),
            {"source": str(path)},
        )
        print(f"{path}: static", flush=True)

    base.attrs = {
        "name": "landcover_features",
        "target_year": year,
        "window_months": spec.months,
        "min_months": spec.min_months,
        "statistics": ",".join(spec.statistics),
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    encoding = {name: {"zlib": True, "complevel": 4, "dtype": "float32"} for name in base.data_vars}
    base.to_netcdf(output, encoding=encoding)
    return output


def _months_in_year(year: int) -> np.ndarray:
    return np.array(
        [f"{year}-{month:02d}-01" for month in range(1, 13)], dtype="datetime64[D]"
    )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--year", type=int, default=2020)
    parser.add_argument(
        "--config", type=Path, default=Path("config/classifications/landcover.yaml")
    )
    parser.add_argument("--derived", type=Path, default=Path("data/derived"))
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    output = args.out or Path(f"data/interim/classification/features_{args.year}.nc")
    path = build(args.year, args.config, args.derived, output)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
