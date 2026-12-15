"""Forecast next month's whole-scene risk proxy directly.

Run from ``projects/diattang``:

    PYTHONPATH=src diattang-venv/bin/python scripts/forecast_risk.py
"""

import argparse
import json
from pathlib import Path

import numpy as np
import rioxarray  # noqa: F401
import xarray as xr
import yaml

from diattang.forecast import kalman_forecast
from diattang.risk import fixed_bounds, monthly_risk


def _load_series(config: dict) -> tuple[dict[str, xr.DataArray], list[dict]]:
    arrays = {}
    sources = []
    for name, spec in config["inputs"].items():
        path = Path(spec["path"])
        with xr.open_dataset(path, decode_coords="all") as dataset:
            if spec["variable"] not in dataset.data_vars:
                raise KeyError(f"{path}: missing {spec['variable']!r}")
            arrays[name] = dataset[spec["variable"]].load()
        times = np.asarray(arrays[name]["t"].values).astype("datetime64[D]")
        sources.append(
            {
                "key": name,
                "path": str(path),
                "variable": spec["variable"],
                "start": str(times[0]),
                "end": str(times[-1]),
            }
        )
    return arrays, sources


def _climatology_forecast(risk: xr.DataArray, target_month: int, min_years: int = 3):
    months = np.asarray(risk["t"].values).astype("datetime64[M]").astype(int) % 12 + 1
    selected = risk.isel(t=np.flatnonzero(months == target_month))
    values = np.asarray(selected.values, dtype=float)
    counts = np.isfinite(values).sum(axis=0)
    with np.errstate(invalid="ignore"):
        median = np.nanmedian(values, axis=0)
    return np.where(counts >= min_years, median, np.nan)


def build(config_path: Path) -> Path:
    config = yaml.safe_load(config_path.read_text())
    output = Path(config["output"]["path"])
    model = config["model"]
    risk_config = config["risk"]

    arrays, sources = _load_series(config)
    bounds = fixed_bounds(
        arrays,
        lower_percentile=float(risk_config["lower_percentile"]),
        upper_percentile=float(risk_config["upper_percentile"]),
    )
    weights = {name: float(w) for name, w in risk_config["weights"].items()}
    risk = monthly_risk(arrays, bounds, weights)
    times = np.asarray(risk["t"].values).astype("datetime64[M]")
    target = times[-1] + np.timedelta64(1, "M")
    target_month = int(target.astype(int) % 12 + 1)

    kalman = kalman_forecast(
        risk,
        transform=str(model["transform"]),
        min_observations=int(model["min_observations"]),
        level_variance=float(model["level_variance"]),
        trend_variance=float(model["trend_variance"]),
        seasonal_variance=float(model["seasonal_variance"]),
        observation_variance=float(model["observation_variance"]),
    ).rename(
        {
            "forecast": "risk_forecast_kalman",
            "state_variance": "risk_state_variance",
            "forecast_variance": "risk_forecast_variance",
            "level": "risk_filtered_level",
            "level_variance": "risk_level_variance",
            "trend_per_year": "risk_trend_per_year",
            "seasonal_amplitude": "risk_seasonal_amplitude",
            "seasonal_peak_month": "risk_seasonal_peak_month",
            "innovation_zscore": "risk_innovation_zscore",
            "observation_count": "risk_observation_count",
        }
    )
    kalman["risk_observation_count"] = kalman["risk_observation_count"].astype(
        np.uint16
    )

    coordinates = {"t": [target.astype("datetime64[ns]")]}
    persistence = (
        risk.isel(t=-1, drop=True)
        .rename("risk_forecast_persistence")
        .expand_dims(coordinates)
    )
    climatology_values = _climatology_forecast(risk, target_month)
    climatology = (
        risk.isel(t=-1, drop=True)
        .copy(data=climatology_values)
        .rename("risk_forecast_climatology")
        .expand_dims(coordinates)
    )

    selected_name = str(config.get("selected_forecast", "kalman"))
    selected_source = {
        "kalman": kalman["risk_forecast_kalman"],
        "persistence": persistence,
        "climatology": climatology,
    }.get(selected_name)
    if selected_source is None:
        raise ValueError(f"unknown selected_forecast: {selected_name}")
    selected = selected_source.rename("risk_forecast").copy()
    selected.attrs.update(risk.attrs)
    selected.attrs["description"] = (
        f"Selected one-month-ahead risk forecast ({selected_name}). "
        "Heuristic proxy, not measured EC/ECe."
    )

    products = [
        kalman,
        persistence.to_dataset(),
        climatology.to_dataset(),
        selected.to_dataset(),
    ]
    static_sources = []
    for spec in config.get("static_inputs", ()):
        path = Path(spec["path"])
        with xr.open_dataset(path, decode_coords="all") as dataset:
            layer = dataset[spec["variable"]].load().rename(spec["key"])
        products.append(layer.to_dataset())
        static_sources.append(
            {"key": spec["key"], "path": str(path), "source_date": spec["source_date"]}
        )

    result = xr.merge(products, join="exact", compat="no_conflicts")
    result.attrs.update(
        {
            "name": config["name"],
            "forecast_month": str(target.astype("datetime64[D]")),
            "forecast_origin": str(times[-1].astype("datetime64[D]")),
            "selected_forecast": selected_name,
            "risk_formula": risk.attrs["formula"],
            "description": config["description"],
            "interpretation": (
                "Forecast of a heuristic whole-scene risk proxy. Not calibrated salinity "
                "probability or EC/ECe. Refresh monthly inputs before operational use."
            ),
        }
    )

    output.parent.mkdir(parents=True, exist_ok=True)
    encoding = {
        name: {
            "zlib": True,
            "complevel": 4,
            "dtype": "uint16" if name.endswith("_observation_count") else "float32",
        }
        for name in result.data_vars
    }
    result.to_netcdf(output, engine="h5netcdf", encoding=encoding)
    metadata = {
        "name": config["name"],
        "sources": sources,
        "static_sources": static_sources,
        "risk_weights": weights,
        "risk_bounds": bounds,
        "risk_finite_fraction": float(np.isfinite(risk.values).mean()),
        "forecast_origin": result.attrs["forecast_origin"],
        "forecast_month": result.attrs["forecast_month"],
        "selected_forecast": selected_name,
        "model": model,
        "validation": "rolling-origin proxy backtest; no independent EC/ECe labels",
        "output": str(output),
    }
    (output.parent / "run_metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n"
    )
    return output


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--config", type=Path, default=Path("config/forecast/risk.yaml")
    )
    args = parser.parse_args(argv)
    print(f"wrote {build(args.config)}")


if __name__ == "__main__":
    main()
