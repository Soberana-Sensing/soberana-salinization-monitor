"""Cross-tabulate innovation diagnostics against HAND, risk, and seasonality.

Run from ``projects/diattang``:

    PYTHONPATH=src diattang-venv/bin/python scripts/diagnose_innovations.py
"""

import argparse
import json
from pathlib import Path

import numpy as np
import rioxarray  # noqa: F401
import xarray as xr
from soberana_toolkit.forecast.backtest import stratified_summary


def _load(path: Path, variable: str) -> xr.DataArray:
    with xr.open_dataset(path, decode_coords="all") as dataset:
        return dataset[variable].load()


def run(derived: Path, output: Path, *, bins: int = 5) -> Path:
    variance = _load(
        derived / "risk_innovation_maps" / "maps.nc", "innovation_variance"
    )
    lag1 = _load(derived / "risk_innovation_maps" / "maps.nc", "innovation_lag1")
    hand = _load(derived / "risk_seasonal_features" / "features.nc", "HAND")
    amplitude = _load(
        derived / "risk_forecast" / "forecast.nc", "risk_seasonal_amplitude"
    ).isel(t=0, drop=True)
    risk_series = _load(derived / "risk_score" / "risk_score.nc", "risk_score")
    with np.errstate(invalid="ignore"):
        mean_risk = risk_series.median("t", skipna=True)

    strata = {
        "hand": np.asarray(hand.values, dtype=float),
        "mean_risk": np.asarray(mean_risk.values, dtype=float),
        "seasonal_amplitude": np.asarray(amplitude.values, dtype=float),
    }
    values = {
        "innovation_variance": np.asarray(variance.values, dtype=float),
        "innovation_lag1": np.asarray(lag1.values, dtype=float),
    }
    flags = {
        "variance_gt_2": (values["innovation_variance"] > 2).astype(float),
        "variance_lt_0.5": (values["innovation_variance"] < 0.5).astype(float),
        "lag1_gt_0.3": (values["innovation_lag1"] > 0.3).astype(float),
    }
    flags["variance_gt_2"][~np.isfinite(values["innovation_variance"])] = np.nan
    flags["variance_lt_0.5"][~np.isfinite(values["innovation_variance"])] = np.nan
    flags["lag1_gt_0.3"][~np.isfinite(values["innovation_lag1"])] = np.nan

    payload = {
        "source_window": (
            f"{str(risk_series['t'].values[0])[:10]} to "
            f"{str(risk_series['t'].values[-1])[:10]} (monthly)"
        ),
        "bins": bins,
        "by_stratum": {
            stratum_name: {
                value_name: stratified_summary(value, stratum_values, bins=bins)
                for value_name, value in values.items()
            }
            for stratum_name, stratum_values in strata.items()
        },
        "flag_shares": {
            stratum_name: {
                flag_name: stratified_summary(flag, stratum_values, bins=bins)
                for flag_name, flag in flags.items()
            }
            for stratum_name, stratum_values in strata.items()
        },
        "interpretation": (
            "Innovation variance near 1 and lag-1 near 0 indicate a well-specified "
            "filter. Strata concentrating high variance or lag-1 flag where the "
            "filter is miscalibrated. Proxy-series diagnostics only."
        ),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")

    for stratum_name in strata:
        print(f"[{stratum_name}]")
        var_rows = payload["by_stratum"][stratum_name]["innovation_variance"]
        lag_rows = payload["by_stratum"][stratum_name]["innovation_lag1"]
        for var_row, lag_row in zip(var_rows, lag_rows, strict=True):
            print(
                f"  bin {var_row['bin']}: "
                f"var median {var_row['median']:.2f}, "
                f"lag1 median {lag_row['median']:.2f}, pixels {var_row['count']}"
            )
    return output


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--derived", type=Path, default=Path("data/derived"))
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("data/interim/forecast/innovation_strata.json"),
    )
    parser.add_argument("--bins", type=int, default=5)
    args = parser.parse_args(argv)
    if args.bins < 2:
        parser.error("bins must be at least 2")
    print(f"wrote {run(args.derived, args.out, bins=args.bins)}")


if __name__ == "__main__":
    main()
