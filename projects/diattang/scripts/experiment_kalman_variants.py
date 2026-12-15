"""Compare trendless and second-harmonic variants on the tuning backtest.

Fits each variant pooled on 2016-01-01 to 2023-12-01, scores 2024-01-01 to
2025-12-01 targets with per-origin standardisation. Run from
``projects/diattang``:

    PYTHONPATH=src diattang-venv/bin/python scripts/experiment_kalman_variants.py
"""

import argparse
import json
from pathlib import Path

import numpy as np
import rioxarray  # noqa: F401
import xarray as xr
import yaml
from forecast_risk import _load_series
from scipy.special import expit

from diattang.forecast import _prepare_series
from diattang.risk import fixed_bounds, monthly_risk, same_month_climatology
from diattang.tuning import fit_pooled_variant


def _design(month: int, *, harmonics: int, trend: bool) -> np.ndarray:
    values = [1.0]
    if trend:
        values.append(0.0)
    for k in range(1, harmonics + 1):
        angle = 2 * np.pi * k * month / 12.0
        values += [np.cos(angle), np.sin(angle)]
    return np.array(values)


def _transition(dim: int, *, trend: bool) -> np.ndarray:
    matrix = np.eye(dim)
    if trend:
        matrix[0, 1] = 1.0
    return matrix


def _generic_forecast(
    history: xr.DataArray,
    *,
    harmonics: int,
    trend: bool,
    q_level: float,
    q_trend: float,
    q_seas: float,
    r: float,
):
    _time_dim, _spatial_dims, shape, times, standardized, valid, center, scale = (
        _prepare_series(history, "logit")
    )
    months = times.astype(int) % 12
    dim = 1 + (1 if trend else 0) + 2 * harmonics
    transition = _transition(dim, trend=trend)
    diagonal = [q_level] + ([q_trend] if trend else []) + [q_seas] * (2 * harmonics)
    process = np.diag(diagonal)
    pixels = standardized.shape[1]
    state = np.zeros((pixels, dim))
    covariance = np.broadcast_to(
        np.diag([r] + ([0.1] if trend else []) + [1.0] * (2 * harmonics)),
        (pixels, dim, dim),
    ).copy()
    initialized = np.zeros(pixels, dtype=bool)
    for index in range(standardized.shape[0]):
        if index:
            state[initialized] = state[initialized] @ transition.T
            covariance[initialized] = (
                transition @ covariance[initialized] @ transition.T + process
            )
        observed = valid[index]
        new = observed & ~initialized
        state[new, 0] = standardized[index, new]
        initialized[new] = True
        update = observed & ~new
        if update.any():
            design = _design(int(months[index]), harmonics=harmonics, trend=trend)
            projected = covariance[update] @ design
            innovation_var = projected @ design + r
            gain = projected / innovation_var[:, None]
            innovation = standardized[index, update] - state[update] @ design
            state[update] += gain * innovation[:, None]
            covariance[update] -= np.einsum("ni,nj->nij", gain, projected)
            covariance[update] = 0.5 * (
                covariance[update] + covariance[update].transpose(0, 2, 1)
            )
    active = (valid.sum(axis=0) >= 36) & initialized
    next_month = int((times[-1] + np.timedelta64(1, "M")).astype(int) % 12)
    design_next = _design(next_month, harmonics=harmonics, trend=trend)
    forecast_state = state @ transition.T
    forecast_covariance = transition @ covariance @ transition.T + process
    forecast_std = forecast_state @ design_next
    var_std = np.einsum("i,nij,j->n", design_next, forecast_covariance, design_next) + r
    forecast = expit(center + scale * forecast_std)
    variance = var_std * scale**2 * (forecast * (1.0 - forecast)) ** 2
    forecast[~active] = np.nan
    variance[~active] = np.nan
    return forecast.reshape(shape), variance.reshape(shape)


def _mae(prediction, actual, valid):
    return (
        float(np.abs(prediction[valid] - actual[valid]).mean())
        if valid.any()
        else np.nan
    )


def _bootstrap(monthly_a, monthly_b):
    a = np.asarray(monthly_a, dtype=float)
    b = np.asarray(monthly_b, dtype=float)
    valid = np.isfinite(a) & np.isfinite(b)
    diffs = a[valid] - b[valid]
    if diffs.size == 0:
        return {"mean_diff": None, "ci_low": None, "ci_high": None}
    rng = np.random.default_rng(42)
    reps = np.array(
        [rng.choice(diffs, size=diffs.size, replace=True).mean() for _ in range(2000)]
    )
    return {
        "mean_diff": float(diffs.mean()),
        "ci_low": float(np.percentile(reps, 2.5)),
        "ci_high": float(np.percentile(reps, 97.5)),
    }


def run(
    config_path: Path,
    output: Path,
    *,
    pixel_stride: int = 15,
    n_train: int = 96,
    validation_months: int = 24,
) -> Path:
    config = yaml.safe_load(config_path.read_text())
    weights = {name: float(w) for name, w in config["risk"]["weights"].items()}
    arrays, _ = _load_series(config)
    sliced = {
        name: data.isel(
            y=slice(None, None, pixel_stride), x=slice(None, None, pixel_stride)
        )
        for name, data in arrays.items()
    }
    times = np.asarray(sliced["CRSI"]["t"].values).astype("datetime64[M]")
    bounds_train = fixed_bounds(
        {name: data.isel(t=slice(0, n_train)) for name, data in sliced.items()},
        lower_percentile=float(config["risk"]["lower_percentile"]),
        upper_percentile=float(config["risk"]["upper_percentile"]),
    )
    risk = monthly_risk(sliced, bounds_train, weights)
    months = times.astype(int) % 12
    pixels = np.asarray(risk.values, dtype=float).reshape(times.size, -1).T

    tuning_path = Path("data/interim/forecast/kalman_tuning.json")
    tuned = (
        json.loads(tuning_path.read_text())["fit"] if tuning_path.is_file() else None
    )
    variants = {
        "trendless_1harm": {
            "harmonics": 1,
            "trend": False,
            "fit": fit_pooled_variant(
                pixels, months, harmonics=1, trend=False, n_train=n_train
            ),
        },
        "trend_2harm": {
            "harmonics": 2,
            "trend": True,
            "fit": fit_pooled_variant(
                pixels, months, harmonics=2, trend=True, n_train=n_train
            ),
        },
    }
    if tuned is not None:
        variants["tuned_1harm_trend"] = {
            "harmonics": 1,
            "trend": True,
            "fit": {
                "q_level": tuned["q_level"],
                "q_trend": tuned["q_trend"],
                "q_seas": tuned["q_seas"],
                "r": tuned["r"],
            },
        }
    default_q = {
        "q_level": float(config["model"]["level_variance"]),
        "q_trend": float(config["model"]["trend_variance"]),
        "q_seas": float(config["model"]["seasonal_variance"]),
        "r": float(config["model"]["observation_variance"]),
    }
    variants["default_1harm_trend"] = {
        "harmonics": 1,
        "trend": True,
        "fit": default_q,
    }

    length = risk.sizes["t"]
    first_target = length - validation_months
    pixel_count = pixels.shape[0]
    z_series = {
        name: np.full((validation_months, pixel_count), np.nan, dtype=np.float32)
        for name in variants
    }
    monthly_mae = {name: [] for name in [*variants, "climatology", "persistence"]}
    totals = {
        name: {"absolute": 0.0, "squared": 0.0, "error": 0.0, "pixels": 0}
        for name in monthly_mae
    }

    for row, target_index in enumerate(range(first_target, length)):
        origin = target_index - 1
        history = risk.isel(t=slice(0, origin + 1))
        actual = np.asarray(risk.isel(t=target_index).values, dtype=float)
        persistence = np.asarray(risk.isel(t=origin).values, dtype=float)
        climatology_da, _ = same_month_climatology(
            history, int(months[target_index] + 1)
        )
        climatology = np.asarray(climatology_da.values, dtype=float)

        predictions = {"climatology": climatology, "persistence": persistence}
        variances = {}
        for name, spec in variants.items():
            params = spec["fit"]
            forecast, variance = _generic_forecast(
                history,
                harmonics=spec["harmonics"],
                trend=spec["trend"],
                q_level=params["q_level"],
                q_trend=params["q_trend"],
                q_seas=params["q_seas"],
                r=params["r"],
            )
            predictions[name] = forecast
            variances[name] = variance

        valid = np.isfinite(actual)
        for prediction in predictions.values():
            valid &= np.isfinite(prediction)
        for variance in variances.values():
            valid &= np.isfinite(variance) & (variance > 0)

        for name, prediction in predictions.items():
            error = prediction[valid] - actual[valid]
            totals[name]["absolute"] += float(np.abs(error).sum())
            totals[name]["squared"] += float((error**2).sum())
            totals[name]["error"] += float(error.sum())
            totals[name]["pixels"] += int(valid.sum())
            monthly_mae[name].append(_mae(prediction, actual, valid))
        flat_valid = valid.ravel()
        for name, variance in variances.items():
            z_series[name][row, flat_valid] = (
                (actual[valid] - predictions[name][valid]) / np.sqrt(variance[valid])
            ).astype(np.float32)

    summary = {}
    for name, total in totals.items():
        pixels_total = total["pixels"]
        summary[name] = {
            "pixel_months": pixels_total,
            "mae": total["absolute"] / pixels_total if pixels_total else None,
            "rmse": float(np.sqrt(total["squared"] / pixels_total))
            if pixels_total
            else None,
            "bias": total["error"] / pixels_total if pixels_total else None,
        }

    def innovation_stats(series):
        finite = series[np.isfinite(series)]
        pairs = [
            (series[i, j], series[i + 1, j])
            for i in range(series.shape[0] - 1)
            for j in range(series.shape[1])
            if np.isfinite(series[i, j]) and np.isfinite(series[i + 1, j])
        ]
        lag1 = None
        if len(pairs) > 2:
            a = np.array([p[0] for p in pairs], dtype=float)
            b = np.array([p[1] for p in pairs], dtype=float)
            lag1 = float(np.corrcoef(a, b)[0, 1])
        return {
            "variance": float(np.var(finite, ddof=1)) if finite.size > 1 else None,
            "lag1_autocorrelation": lag1,
            "count": int(finite.size),
        }

    payload = {
        "bounds_from_training_window_only": True,
        "n_train": n_train,
        "train_end": str(times[n_train - 1].astype("datetime64[D]")),
        "validation_start": str(times[first_target].astype("datetime64[D]")),
        "validation_end": str(times[-1].astype("datetime64[D]")),
        "pixel_stride": pixel_stride,
        "sampled_pixels": int(pixel_count),
        "fits": {name: spec["fit"] for name, spec in variants.items()},
        "summary": summary,
        "monthly_mae": monthly_mae,
        "bootstrap_vs_climatology": {
            name: _bootstrap(monthly_mae[name], monthly_mae["climatology"])
            for name in variants
        },
        "innovation": {name: innovation_stats(z_series[name]) for name in variants},
        "interpretation": (
            "Variant experiment on sampled pixels with training-window bounds. "
            "Proxy-series scoring only, not EC validation."
        ),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    return output


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--config", type=Path, default=Path("config/forecast/risk.yaml")
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("data/interim/forecast/kalman_variants.json"),
    )
    parser.add_argument("--pixel-stride", type=int, default=15)
    parser.add_argument("--n-train", type=int, default=96)
    parser.add_argument("--validation-months", type=int, default=24)
    args = parser.parse_args(argv)
    result = run(
        args.config,
        args.out,
        pixel_stride=args.pixel_stride,
        n_train=args.n_train,
        validation_months=args.validation_months,
    )
    payload = json.loads(result.read_text())
    for name, values in payload["summary"].items():
        print(name, "MAE", round(values["mae"], 4) if values["mae"] else values["mae"])
    print("bootstrap vs climatology:", payload["bootstrap_vs_climatology"])
    print("innovation:", payload["innovation"])
    print(f"wrote {result}")


if __name__ == "__main__":
    main()
