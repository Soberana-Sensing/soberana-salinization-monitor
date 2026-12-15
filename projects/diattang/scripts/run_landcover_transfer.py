"""Train on one label year and score against another.

Usage: python scripts/run_landcover_transfer.py \
    --train-year 2015 --train-features data/interim/classification/features_2016.nc \
    --test-year 2020 --test-features data/interim/classification/features_2020.nc
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import xarray as xr
import yaml

from soberana_toolkit.classification.compare import compare_categorical
from soberana_toolkit.classification.labels import canonical_labels
from soberana_toolkit.classification.model import build_training_table, new_classifier
from soberana_toolkit.classification.taxonomy import TAXONOMY_V1


def run(
    train_year: int,
    train_features: Path,
    test_year: int,
    test_features: Path,
    derived: Path,
    config_path: Path,
    pixel_fraction: float,
) -> dict:
    config = yaml.safe_load(config_path.read_text())
    source = config["taxonomy"]["source"]
    train_table = _table(train_year, train_features, derived, source, pixel_fraction)
    test_table = _table(test_year, test_features, derived, source, pixel_fraction)

    model = new_classifier()
    model.fit(train_table.features, train_table.labels)
    predictions = model.predict(test_table.features).astype(np.int16)
    comparison = compare_categorical(
        test_table.labels, predictions, labels=TAXONOMY_V1.labels()
    )
    report = {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "train_label_year": train_year,
        "train_features": str(train_features),
        "test_label_year": test_year,
        "test_features": str(test_features),
        "train_rows": train_table.rows,
        "test_rows": test_table.rows,
        "pixel_fraction": pixel_fraction,
        "comparison": comparison,
    }
    _print(comparison, train_table.rows, test_table.rows)
    return _json_ready(report)


def _table(year, features_path, derived, source, pixel_fraction):
    labels = canonical_labels(
        derived / f"geosenegal_occsol_{year}" / "occsol.nc",
        variable="occsol",
        taxonomy=TAXONOMY_V1,
        source=source,
    )
    with xr.open_dataset(features_path, decode_coords="all") as dataset:
        features = dataset.load()
    return build_training_table(
        features,
        labels,
        months=features["t"].values,
        pixel_fraction=pixel_fraction,
    )


def _print(comparison, train_rows, test_rows):
    print(
        f"\ntrain {train_rows:,} rows, test {test_rows:,} rows\n"
        f"accuracy {comparison.accuracy:.3f}  kappa {comparison.kappa:.3f}  "
        f"macro F1 {comparison.macro_f1:.3f}"
    )
    for score in comparison.scores:
        print(
            f"  {score.code} {score.label:<18s} support {score.support:7,d}  "
            f"precision {score.precision:.3f}  recall {score.recall:.3f}  "
            f"F1 {score.f1:.3f}  IoU {score.iou:.3f}"
        )


def _json_ready(value):
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, (np.floating, np.integer)):
        return value.item()
    if isinstance(value, dict):
        return {key: _json_ready(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_ready(item) for item in value]
    if hasattr(value, "__dict__"):
        return _json_ready(vars(value))
    return value


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--train-year", type=int, default=2015)
    parser.add_argument("--train-features", type=Path, default=None)
    parser.add_argument("--test-year", type=int, default=2020)
    parser.add_argument("--test-features", type=Path, default=None)
    parser.add_argument("--derived", type=Path, default=Path("data/derived"))
    parser.add_argument(
        "--config", type=Path, default=Path("config/classifications/landcover.yaml")
    )
    parser.add_argument("--pixel-fraction", type=float, default=0.5)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    train_features = args.train_features or Path(
        f"data/interim/classification/features_{args.train_year + 1}.nc"
    )
    test_features = args.test_features or Path(
        f"data/interim/classification/features_{args.test_year}.nc"
    )
    report = run(
        args.train_year,
        train_features,
        args.test_year,
        test_features,
        args.derived,
        args.config,
        args.pixel_fraction,
    )
    output = args.out or Path(
        f"data/interim/classification/transfer_{args.train_year}_to_{args.test_year}.json"
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2))
    print(f"\nwrote {output}")


if __name__ == "__main__":
    main()
