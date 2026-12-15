"""Compare forecast methods per HAND quintile on the tuning backtest.

Bounds and training window follow config ``tuning.train_end``; targets are
the following ``validation_months`` months. Run from ``projects/diattang``:

    diattang-venv/bin/python scripts/compare_stratum_methods.py
"""

import argparse
import json
from pathlib import Path

import numpy as np
import rioxarray  # noqa: F401
import xarray as xr
import yaml
from soberana_toolkit.forecast.backtest import (
    bootstrap_month_diff,
    metric_sums,
)
from soberana_toolkit.forecast.climatology import (
    climatology_anomalies,
    same_month_climatology,
)
from soberana_toolkit.forecast.filter import kalman_forecast
from soberana_toolkit.forecast.run import load_series
from soberana_toolkit.forecast.score import fixed_bounds, weighted_index_score

METHODS = ("climatology", "persistence", "kalman_1harm", "kalman_2harm", "anomaly_ar1")


def run(
    config_path: Path,
    output: Path,
    *,
    derived: Path = Path("data/derived"),
    pixel_stride: int = 15,
    bins: int = 5,
) -> Path:
    config = yaml.safe_load(config_path.read_text())
    risk_config = config["risk"]
    model = config["model"]
    tuning = config.get("tuning", {})
    validation_months = int(tuning.get("validation_months", 24))

    arrays, _ = load_series(config)
    sliced = {
        name: data.isel(
            y=slice(None, None, pixel_stride), x=slice(None, None, pixel_stride)
        )
        for name, data in arrays.items()
    }
    times = np.asarray(next(iter(sliced.values()))["t"].values).astype("datetime64[M]")
    train_end = np.datetime64(tuning.get("train_end", "2023-12-01"), "M")
    n_train = int((times <= train_end).sum())
    bounds = fixed_bounds(
        {name: data.isel(t=slice(0, n_train)) for name, data in sliced.items()},
        lower_percentile=float(risk_config["lower_percentile"]),
        upper_percentile=float(risk_config["upper_percentile"]),
    )
    components = {name: int(s) for name, s in risk_config["components"].items()}
    weights = {name: float(w) for name, w in risk_config["weights"].items()}
    risk = weighted_index_score(sliced, components, bounds, weights)
    months = times.astype(int) % 12

    with xr.open_dataset(
        derived / "risk_seasonal_features" / "features.nc", decode_coords="all"
    ) as dataset:
        hand = (
            dataset["HAND"]
            .isel(y=slice(None, None, pixel_stride), x=slice(None, None, pixel_stride))
            .load()
        )
    hand_values = np.asarray(hand.values, dtype=float).ravel()
    finite_hand = hand_values[np.isfinite(hand_values)]
    edges = np.unique(np.nanpercentile(finite_hand, np.linspace(0, 100, bins + 1)))
    hand_bin = np.full(hand_values.shape, -1, dtype=int)
    if edges.size > 1:
        finite_mask = np.isfinite(hand_values)
        hand_bin[finite_mask] = np.digitize(
            hand_values[finite_mask], edges[1:-1], right=False
        )

    variances = {
        "level_variance": float(model["level_variance"]),
        "trend_variance": float(model["trend_variance"]),
        "seasonal_variance": float(model["seasonal_variance"]),
        "observation_variance": float(model["observation_variance"]),
    }
    length = risk.sizes["t"]
    first_target = length - validation_months
    if first_target < n_train:
        raise ValueError("validation window overlaps the training window")

    totals = {
        name: {"absolute": 0.0, "squared": 0.0, "error": 0.0, "pixels": 0}
        for name in METHODS
    }
    stratum_totals = {
        b: {
            name: {"absolute": 0.0, "squared": 0.0, "error": 0.0, "pixels": 0}
            for name in METHODS
        }
        for b in range(bins)
    }
    monthly_mae = {name: [] for name in METHODS}
    stratum_monthly_mae = {b: {name: [] for name in METHODS} for b in range(bins)}

    def accumulate(store, method, prediction, actual, valid):
        sums = metric_sums(prediction, actual, valid)
        store[method]["absolute"] += sums["absolute_error_sum"]
        store[method]["squared"] += sums["squared_error_sum"]
        store[method]["error"] += sums["error_sum"]
        store[method]["pixels"] += sums["pixels"]
        return sums

    for target_index in range(first_target, length):
        origin = target_index - 1
        history = risk.isel(t=slice(0, origin + 1))
        actual = np.asarray(risk.isel(t=target_index).values, dtype=float)
        persistence = np.asarray(risk.isel(t=origin).values, dtype=float)
        climatology_da, _ = same_month_climatology(
            history, int(months[target_index] + 1)
        )
        climatology = np.asarray(climatology_da.values, dtype=float)

        kalman1 = kalman_forecast(
            history, transform="logit", harmonics=1, trend=True, **variances
        )
        kalman2 = kalman_forecast(
            history, transform="logit", harmonics=2, trend=True, **variances
        )

        anomalies = climatology_anomalies(history)
        anomaly_values = np.asarray(anomalies.values, dtype=float).reshape(
            anomalies.sizes["t"], -1
        )
        phi_by_bin = {}
        for b in range(bins):
            pixels_in_bin = hand_bin == b
            first = anomaly_values[:-1][:, pixels_in_bin].ravel()
            second = anomaly_values[1:][:, pixels_in_bin].ravel()
            pairs = np.isfinite(first) & np.isfinite(second)
            denom = float((first[pairs] ** 2).sum()) if pairs.any() else 0.0
            phi = (
                float((first[pairs] * second[pairs]).sum() / denom)
                if denom > 0
                else 0.0
            )
            phi_by_bin[b] = float(np.clip(phi, -0.95, 0.95))
        phi_flat = np.array(
            [phi_by_bin.get(int(b), 0.0) for b in hand_bin], dtype=float
        ).reshape(actual.shape)
        last_anomaly = anomaly_values[-1].reshape(actual.shape)
        anomaly_forecast = climatology + phi_flat * np.where(
            np.isfinite(last_anomaly), last_anomaly, 0.0
        )
        anomaly_forecast = np.clip(anomaly_forecast, 0.0, 1.0)

        predictions = {
            "climatology": climatology,
            "persistence": persistence,
            "kalman_1harm": np.asarray(
                kalman1["forecast"].isel(t=0).values, dtype=float
            ),
            "kalman_2harm": np.asarray(
                kalman2["forecast"].isel(t=0).values, dtype=float
            ),
            "anomaly_ar1": anomaly_forecast,
        }
        valid = np.isfinite(actual)
        for prediction in predictions.values():
            valid &= np.isfinite(prediction)

        for name, prediction in predictions.items():
            sums = accumulate(totals, name, prediction, actual, valid)
            monthly_mae[name].append(
                sums["absolute_error_sum"] / sums["pixels"]
                if sums["pixels"]
                else np.nan
            )
            for b in range(bins):
                stratum_valid = valid & (hand_bin.reshape(actual.shape) == b)
                stratum_sums = accumulate(
                    stratum_totals[b], name, prediction, actual, stratum_valid
                )
                stratum_monthly_mae[b][name].append(
                    stratum_sums["absolute_error_sum"] / stratum_sums["pixels"]
                    if stratum_sums["pixels"]
                    else np.nan
                )

    def summarise(store):
        result = {}
        for name, total in store.items():
            pixels = total["pixels"]
            result[name] = {
                "pixel_months": pixels,
                "mae": total["absolute"] / pixels if pixels else None,
                "rmse": float(np.sqrt(total["squared"] / pixels)) if pixels else None,
                "bias": total["error"] / pixels if pixels else None,
            }
        return result

    payload = {
        "train_end": str(times[n_train - 1].astype("datetime64[D]")),
        "validation_start": str(times[first_target].astype("datetime64[D]")),
        "validation_end": str(times[-1].astype("datetime64[D]")),
        "pixel_stride": pixel_stride,
        "hand_bin_edges": [float(e) for e in edges],
        "overall": summarise(totals),
        "by_hand_quintile": {str(b): summarise(stratum_totals[b]) for b in range(bins)},
        "bootstrap_vs_climatology_overall": {
            name: bootstrap_month_diff(monthly_mae[name], monthly_mae["climatology"])
            for name in METHODS
            if name != "climatology"
        },
        "bootstrap_vs_climatology_by_hand_quintile": {
            str(b): {
                name: bootstrap_month_diff(
                    stratum_monthly_mae[b][name], stratum_monthly_mae[b]["climatology"]
                )
                for name in METHODS
                if name != "climatology"
            }
            for b in range(bins)
        },
        "interpretation": (
            "Sampled-pixel method comparison with training-window bounds. "
            "Proxy-series scoring only, not EC validation."
        ),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")

    print(
        "overall MAE:", {k: round(v["mae"], 4) for k, v in payload["overall"].items()}
    )
    for b in range(bins):
        row = payload["by_hand_quintile"][str(b)]
        best = min(
            row, key=lambda k: row[k]["mae"] if row[k]["mae"] is not None else np.inf
        )
        print(
            f"HAND bin {b}: best={best} MAE={row[best]['mae']:.4f} "
            f"(clim {row['climatology']['mae']:.4f}, "
            f"k1 {row['kalman_1harm']['mae']:.4f}, "
            f"k2 {row['kalman_2harm']['mae']:.4f}, "
            f"ar1 {row['anomaly_ar1']['mae']:.4f})"
        )
    return output


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--config", type=Path, default=Path("config/forecast/risk.yaml")
    )
    parser.add_argument("--derived", type=Path, default=Path("data/derived"))
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("data/interim/forecast/stratum_methods.json"),
    )
    parser.add_argument("--pixel-stride", type=int, default=15)
    parser.add_argument("--bins", type=int, default=5)
    args = parser.parse_args(argv)
    if args.pixel_stride < 1 or args.bins < 2:
        parser.error("pixel-stride must be positive and bins at least 2")
    print(
        f"wrote {run(args.config, args.out, derived=args.derived, pixel_stride=args.pixel_stride, bins=args.bins)}"
    )


if __name__ == "__main__":
    main()
