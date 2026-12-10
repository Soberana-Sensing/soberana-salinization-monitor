"""Train and score the land-cover baseline for one label year.

Usage: python scripts/run_landcover_baseline.py --year 2020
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
from soberana_toolkit.classification.model import (
    build_training_table,
    cross_validate_spatial,
)
from soberana_toolkit.classification.taxonomy import TAXONOMY_V1


def run(
    year: int,
    features_path: Path,
    derived: Path,
    config_path: Path,
    pixel_fraction: float,
    block_m: float,
    n_splits: int,
) -> dict:
    config = yaml.safe_load(config_path.read_text())
    source = config["taxonomy"]["source"]
    labels = canonical_labels(
        derived / f"geosenegal_occsol_{year}" / "occsol.nc",
        variable="occsol",
        taxonomy=TAXONOMY_V1,
        source=source,
    )
    with xr.open_dataset(features_path, decode_coords="all") as dataset:
        features = dataset.load()

    table = build_training_table(
        features,
        labels,
        months=features["t"].values,
        pixel_fraction=pixel_fraction,
    )
    print(
        f"{table.rows:,} rows, {len(table.feature_names)} features, "
        f"{np.unique(table.labels).size} classes",
        flush=True,
    )
    baseline = _majority_baseline(table.labels)
    result = cross_validate_spatial(
        table,
        block_m=block_m,
        n_splits=n_splits,
        class_labels=TAXONOMY_V1.labels(),
    )
    report = {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "label_year": year,
        "features": str(features_path),
        "rows": table.rows,
        "feature_count": len(table.feature_names),
        "pixel_fraction": pixel_fraction,
        "block_m": block_m,
        "n_splits": n_splits,
        "model": result.comparison,
        "folds": list(result.fold_scores),
        "majority": baseline,
    }
    _print_comparison("M1 gradient boosting", result.comparison, result.fold_scores)
    _print_comparison("M0 majority", baseline, ())
    return _json_ready(report)


def _majority_baseline(labels: np.ndarray):
    values, counts = np.unique(labels, return_counts=True)
    majority = int(values[np.argmax(counts)])
    prediction = np.full(labels.size, majority, dtype=np.int16)
    return compare_categorical(labels, prediction, labels=TAXONOMY_V1.labels())


def _print_comparison(title, comparison, folds):
    print(f"\n{title}", flush=True)
    if folds:
        print("  folds: " + ", ".join(f"{score:.3f}" for score in folds))
    print(
        f"  accuracy {comparison.accuracy:.3f}  kappa {comparison.kappa:.3f}  "
        f"macro F1 {comparison.macro_f1:.3f}  n {comparison.valid_pixels:,}"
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
    parser.add_argument("--year", type=int, default=2020)
    parser.add_argument("--features", type=Path, default=None)
    parser.add_argument("--derived", type=Path, default=Path("data/derived"))
    parser.add_argument(
        "--config", type=Path, default=Path("config/classifications/landcover.yaml")
    )
    parser.add_argument("--pixel-fraction", type=float, default=0.5)
    parser.add_argument("--block-m", type=float, default=1000.0)
    parser.add_argument("--splits", type=int, default=5)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    features = args.features or Path(
        f"data/interim/classification/features_{args.year}.nc"
    )
    report = run(
        args.year,
        features,
        args.derived,
        args.config,
        args.pixel_fraction,
        args.block_m,
        args.splits,
    )
    output = args.out or Path(f"data/interim/classification/baseline_{args.year}.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2))
    print(f"\nwrote {output}")


if __name__ == "__main__":
    main()
