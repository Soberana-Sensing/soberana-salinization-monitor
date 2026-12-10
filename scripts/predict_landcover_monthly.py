"""Fit the 2020 land-cover model and write monthly class and probability rasters.

Usage: python scripts/predict_landcover_monthly.py --start-year 2020 --end-year 2025
"""

import argparse
import json
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import numpy as np
import rioxarray  # noqa: F401
import xarray as xr
import yaml

from soberana_toolkit.classification.labels import canonical_labels
from soberana_toolkit.classification.model import (
    build_training_table,
    new_classifier,
    prediction_matrix,
    save_model,
)
from soberana_toolkit.classification.taxonomy import TAXONOMY_V1
from soberana_toolkit.grid import load_grid


def run(
    train_year: int,
    start_year: int,
    end_year: int,
    features_dir: Path,
    derived: Path,
    config_path: Path,
    output: Path,
    model_path: Path,
) -> Path:
    config = yaml.safe_load(config_path.read_text())
    source = config["taxonomy"]["source"]
    labels = canonical_labels(
        derived / f"geosenegal_occsol_{train_year}" / "occsol.nc",
        variable="occsol",
        taxonomy=TAXONOMY_V1,
        source=source,
    )
    train_features_path = features_dir / f"features_{train_year}.nc"
    with xr.open_dataset(train_features_path, decode_coords="all") as dataset:
        train_features = dataset.load()
    table = build_training_table(
        train_features,
        labels,
        months=train_features["t"].values,
        pixel_fraction=1.0,
    )
    print(f"training on {table.rows:,} rows, {len(table.feature_names)} features", flush=True)
    model = new_classifier()
    model.fit(table.features, table.labels)
    classes = tuple(int(value) for value in model.classes_)
    labels_by_code = TAXONOMY_V1.bilingual_labels()
    keys_by_code = {item.code: item.key for item in TAXONOMY_V1.classes}

    months, y, x = _predict_years(
        model,
        table.feature_names,
        classes,
        start_year,
        end_year,
        features_dir,
    )
    _write(
        model,
        months,
        y,
        x,
        classes,
        keys_by_code,
        labels_by_code,
        output,
        model_path,
        train_year,
        table,
        config,
    )
    return output


def _predict_years(model, feature_names, classes, start_year, end_year, features_dir):
    months = []
    y = x = None
    for year in range(start_year, end_year + 1):
        path = features_dir / f"features_{year}.nc"
        with xr.open_dataset(path, decode_coords="all") as dataset:
            features = dataset.load()
            y = features["y"].values
            x = features["x"].values
        names = tuple(
            name for name, value in features.data_vars.items() if value.dims == ("t", "y", "x")
        )
        if names != feature_names:
            raise ValueError(f"{path}: feature variables differ from the training stack")
        for time in features["t"].values:
            matrix, _, shape = prediction_matrix(features, time)
            valid = np.isfinite(matrix[:, feature_names.index("NDVI_mean")])
            probability = np.full((matrix.shape[0], len(classes)), np.nan, dtype=np.float32)
            if valid.any():
                probability[valid] = model.predict_proba(matrix[valid]).astype(np.float32)
            order = np.argsort(-probability, axis=1)
            predicted = np.array(classes, dtype=np.int16)[order[:, 0]]
            predicted[~valid] = 0
            confidence = probability[np.arange(probability.shape[0]), order[:, 0]]
            second = np.array(classes, dtype=np.int16)[order[:, 1]]
            second[~valid] = 0
            months.append(
                {
                    "t": np.datetime64(time, "ns"),
                    "class": predicted.reshape(shape),
                    "probability": probability.reshape((*shape, len(classes))).transpose(2, 0, 1),
                    "confidence": confidence.reshape(shape),
                    "second_class": second.reshape(shape),
                }
            )
        print(f"{path}: {len(months)} months", flush=True)
    return months, y, x


def _write(
    model,
    months,
    y,
    x,
    classes,
    keys_by_code,
    labels_by_code,
    output,
    model_path,
    train_year,
    table,
    config,
):
    grid_sha256 = load_grid(config["grid"], directory="config/grids").sha256()
    legend = ";".join(f"{code}={labels_by_code[code]}" for code in classes)
    dataset = xr.Dataset(
        {
            "class": (
                ("t", "y", "x"),
                np.stack([month["class"] for month in months]),
                {
                    "long_name": "land-cover class",
                    "units": "1",
                    "legend": legend,
                    "description": "Canonical land-cover class from the monthly classifier.",
                },
            ),
            **{
                f"prob_{keys_by_code[code]}": (
                    ("t", "y", "x"),
                    np.stack([month["probability"][index] for month in months]),
                    {
                        "long_name": f"probability of {labels_by_code[code]}",
                        "units": "1",
                        "description": "Classifier probability for this class.",
                    },
                )
                for index, code in enumerate(classes)
            },
            "confidence": (
                ("t", "y", "x"),
                np.stack([month["confidence"] for month in months]),
                {
                    "long_name": "class confidence",
                    "units": "1",
                    "description": "Probability of the assigned class.",
                },
            ),
            "second_class": (
                ("t", "y", "x"),
                np.stack([month["second_class"] for month in months]),
                {
                    "long_name": "second most likely class",
                    "units": "1",
                    "description": (
                        "Second most likely canonical class, using the same codes as `class`; "
                        "its legend is omitted so the browser lists one class source, not two."
                    ),
                },
            ),
        },
        coords={
            "t": np.array([month["t"] for month in months]),
            "y": y,
            "x": x,
        },
        attrs={
            "title": "Monthly land-cover classification",
            "taxonomy_version": TAXONOMY_V1.version,
            "classes": legend,
            "model_version": f"hist_gradient_boosting_{train_year}",
            "training_label_years": str(train_year),
            "feature_window_months": int(config["features"]["window_months"]),
            "grid": config["grid"],
            "grid_sha256": grid_sha256,
            "code_version": _package_version(),
            "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "usage": "analysis",
            "description": (
                "Monthly canonical land-cover class and class probabilities from Sentinel-1, "
                "Sentinel-2, and terrain features. Weak labels from Géo Sénégal reference years "
                "2015 and 2020; not independently validated."
            ),
        },
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    encoding = {
        name: {"zlib": True, "complevel": 4, "dtype": "float32"}
        for name in dataset.data_vars
        if name not in {"class", "second_class"}
    }
    encoding["class"] = {"zlib": True, "complevel": 4, "dtype": "int16"}
    encoding["second_class"] = {"zlib": True, "complevel": 4, "dtype": "int16"}
    dataset.to_netcdf(output, encoding=encoding)

    model_path.parent.mkdir(parents=True, exist_ok=True)
    metadata = {
        "model": "hist_gradient_boosting",
        "train_label_year": train_year,
        "feature_names": list(table.feature_names),
        "feature_window_months": int(config["features"]["window_months"]),
        "taxonomy_version": TAXONOMY_V1.version,
        "classes": legend,
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "training_rows": table.rows,
    }
    save_model(model, model_path, metadata)
    model_path.with_suffix(".json").write_text(json.dumps(metadata, indent=2))
    _write_run_metadata(output, dataset, metadata, config)
    print(f"wrote {output}, {model_path}, {output.parent / 'run_metadata.json'}")


def _write_run_metadata(output: Path, dataset: xr.Dataset, metadata: dict, config: dict) -> None:
    """Match the project convention: provenance JSON beside every derived product."""
    grid = yaml.safe_load((Path("config/grids") / f"{config['grid']}.yaml").read_text())
    aoi = Path("data/aoi/diattang.geojson")
    times = np.asarray(dataset["t"].values)
    run = {
        "name": config["name"],
        "group": config.get("group", "classification"),
        "provider": (
            "soberana-toolkit baseline classifier, trained on Géo Sénégal OCCSOL reference "
            f"years {config['labels']['years']}"
        ),
        "citation": (
            "Géo Sénégal OCCSOL, Sénégal Numérique SA (portal download), no citation published; "
            "Sentinel-1/2 via Copernicus Data Space openEO; GLO-30 and DeltaDTM terrain."
        ),
        "acquisition_date": "no date published (label reference years 2015 and 2020)",
        "label_reference_years": config["labels"]["years"],
        "grid": config["grid"],
        "crs": grid["crs"],
        "resolution": grid["resolution"],
        "time_start": str(times.min().astype("datetime64[D]")),
        "time_end": str(times.max().astype("datetime64[D]")),
        "aoi_geojson": str(aoi),
        "grid_sha256": dataset.attrs.get("grid_sha256"),
        "taxonomy_version": TAXONOMY_V1.version,
        "classes": metadata["classes"],
        "feature_window_months": metadata["feature_window_months"],
        "training_label_years": [metadata["train_label_year"]],
        "training_rows": metadata["training_rows"],
        "model": metadata["model"],
        "code_version": _package_version(),
        "generated_utc": metadata["generated_utc"],
        "usage": "analysis",
        "validation": (
            "in-year spatial-block cross-validation and a 2015->2020 transfer against weak "
            "polygon labels; no independent sample yet"
        ),
        "outputs": [str(output)],
    }
    (output.parent / "run_metadata.json").write_text(
        json.dumps(run, indent=2, ensure_ascii=False)
    )


def _package_version() -> str:
    try:
        return version("soberana-toolkit")
    except PackageNotFoundError:
        return "unknown"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--train-year", type=int, default=2020)
    parser.add_argument("--start-year", type=int, default=2020)
    parser.add_argument("--end-year", type=int, default=2025)
    parser.add_argument("--features-dir", type=Path, default=Path("data/interim/classification"))
    parser.add_argument("--derived", type=Path, default=Path("data/derived"))
    parser.add_argument(
        "--config", type=Path, default=Path("config/classifications/landcover.yaml")
    )
    parser.add_argument(
        "--out", type=Path, default=Path("data/derived/landcover_monthly/landcover_monthly.nc")
    )
    parser.add_argument(
        "--model-out", type=Path, default=Path("data/models/landcover/landcover_2020.joblib")
    )
    args = parser.parse_args(argv)
    run(
        args.train_year,
        args.start_year,
        args.end_year,
        args.features_dir,
        args.derived,
        args.config,
        args.out,
        args.model_out,
    )


if __name__ == "__main__":
    main()
