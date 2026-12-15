"""Build the observed January 2026 risk map from the validation composite.

Bounds and weights come from the forecast configuration (main series
2016-01-01 to 2025-12-01); indices come from the validation composite dated
2026-01-01. Run from ``projects/diattang``:

    PYTHONPATH=src diattang-venv/bin/python scripts/build_observed_risk.py
"""

import argparse
import json
from pathlib import Path

import rioxarray  # noqa: F401
import xarray as xr
import yaml
from forecast_risk import _load_series

from diattang.risk import comparison_metrics, fixed_bounds, monthly_risk

FORECAST_VARIABLES = (
    "risk_forecast",
    "risk_forecast_kalman",
    "risk_forecast_persistence",
    "risk_forecast_climatology",
)


def build(
    config_path: Path,
    validation_dir: Path,
    output: Path,
    forecast_path: Path,
) -> Path:
    config = yaml.safe_load(config_path.read_text())
    risk_config = config["risk"]
    weights = {name: float(w) for name, w in risk_config["weights"].items()}

    main_arrays, sources = _load_series(config)
    bounds = fixed_bounds(
        main_arrays,
        lower_percentile=float(risk_config["lower_percentile"]),
        upper_percentile=float(risk_config["upper_percentile"]),
    )
    main_times = main_arrays["CRSI"]["t"].values
    bounds_window = f"{str(main_times[0])[:10]} to {str(main_times[-1])[:10]} (monthly)"

    validation_arrays = {}
    for name, spec in config["inputs"].items():
        path = validation_dir / f"{spec['variable']}.nc"
        with xr.open_dataset(path, decode_coords="all") as dataset:
            validation_arrays[name] = dataset[spec["variable"]].load()

    observed = monthly_risk(validation_arrays, bounds, weights).rename("risk_observed")
    observed.attrs.update(
        {
            "description": (
                "Observed January 2026 risk proxy from the validation Sentinel-2 "
                "composite, using scaling bounds and weights from the main series. "
                "Heuristic proxy, not measured EC/ECe."
            ),
            "bounds_series_window": bounds_window,
            "validation_source": str(validation_dir),
        }
    )

    comparison = {}
    if forecast_path.is_file():
        observed_2d = observed.isel(t=0, drop=True)
        with xr.open_dataset(forecast_path, decode_coords="all") as dataset:
            for variable in FORECAST_VARIABLES:
                if variable not in dataset.data_vars:
                    continue
                forecast_2d, target_2d = xr.align(
                    dataset[variable].isel(t=0, drop=True).load(),
                    observed_2d,
                    join="exact",
                )
                comparison[variable] = comparison_metrics(
                    forecast_2d.values, target_2d.values
                )

    comparison_metadata = {
        "name": "risk_observed_2026_01",
        "observed_month": str(observed["t"].values[0])[:10],
        "validation_source": str(validation_dir),
        "bounds_series_window": bounds_window,
        "sources": sources,
        "risk_weights": weights,
        "risk_bounds": bounds,
        "forecast_comparison": comparison,
        "validation": (
            "one-month observed check only; not a substitute for the rolling-origin "
            "backtest or independent EC/ECe samples"
        ),
        "output": str(output),
    }

    output.parent.mkdir(parents=True, exist_ok=True)
    observed.to_dataset().to_netcdf(
        output,
        engine="h5netcdf",
        encoding={"risk_observed": {"zlib": True, "complevel": 4, "dtype": "float32"}},
    )
    (output.parent / "run_metadata.json").write_text(
        json.dumps(comparison_metadata, indent=2, ensure_ascii=False) + "\n"
    )
    for variable, metrics in comparison.items():
        print(variable, metrics)
    return output


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--config", type=Path, default=Path("config/forecast/risk.yaml")
    )
    parser.add_argument(
        "--validation-dir",
        type=Path,
        default=Path("data/validation/s2_l2a_monthly_2026_01"),
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("data/derived/risk_observed_2026_01/risk_observed.nc"),
    )
    parser.add_argument(
        "--forecast",
        type=Path,
        default=Path("data/derived/risk_forecast/forecast.nc"),
    )
    args = parser.parse_args(argv)
    print(f"wrote {build(args.config, args.validation_dir, args.out, args.forecast)}")


if __name__ == "__main__":
    main()
