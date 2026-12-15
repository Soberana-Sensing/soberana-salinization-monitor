"""Build a cached land-cover feature stack for one target year.

Usage: python scripts/build_landcover_features.py --year 2020
"""

import argparse
from pathlib import Path

import rioxarray  # noqa: F401
import yaml
from soberana_toolkit.classification.features import (
    build_feature_stack,
    months_in_year,
)
from soberana_toolkit.products import write_product

GROUPS = (("s2", "s2_l2a_monthly"), ("s1_ascending", "s1_grd_monthly"))


def build(year: int, config_path: Path, derived: Path, output: Path) -> Path:
    config = yaml.safe_load(config_path.read_text())
    features = config["features"]
    temporal = [
        {"product": directory, "variable": name}
        for group, directory in GROUPS
        for name in features.get(group, [])
    ]
    stack_config = {
        "window_months": features["window_months"],
        "min_window_months": features["min_window_months"],
        "statistics": features.get("statistics", ("mean", "min", "max")),
        "temporal": temporal,
        "static": features.get("static", []),
    }
    dataset = build_feature_stack(stack_config, derived, months=months_in_year(year))
    dataset.attrs.update({"name": "landcover_features", "target_year": year})
    encoding = {
        name: {"zlib": True, "complevel": 4, "dtype": "float32"}
        for name in dataset.data_vars
    }
    return write_product(dataset, output, None, encoding=encoding)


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
