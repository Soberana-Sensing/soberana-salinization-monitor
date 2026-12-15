"""Pooled-likelihood tuning of Kalman variances for the risk series.

Custom statsmodels model matching the production filter: time-varying design
h_t = [1, 0, cos(2*pi*m/12), sin(2*pi*m/12)], static harmonic coefficients in
the transition, Q = diag(q_level, q_trend, q_seas, q_seas). Fitting happens on
robustly standardised logit-risk y_t from the training window only.
"""

from typing import ClassVar

import numpy as np
from scipy.optimize import minimize
from statsmodels.tsa.statespace.mlemodel import MLEModel

_TRANSITION = np.array(
    [
        [1.0, 1.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, 1.0, 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ]
)


class SeasonalLLT(MLEModel):
    """y_t = level + a*cos(2*pi*m/12) + b*sin(2*pi*m/12) + eps.

    State = [level, trend, a, b], matching the production filter.
    """

    param_names: ClassVar = ["q_level", "q_trend", "q_seas", "r"]

    def __init__(self, y, month, P0=(0.25, 0.1, 1.0, 1.0)):
        y = np.asarray(y, dtype=float)
        n = len(y)
        super().__init__(y, k_states=4, k_posdef=4)
        angle = 2 * np.pi * np.asarray(month) / 12.0
        design = np.zeros((1, 4, n))
        design[0, 0, :] = 1.0
        design[0, 2, :] = np.cos(angle)
        design[0, 3, :] = np.sin(angle)
        self.ssm["design"] = design
        self.ssm["transition"] = _TRANSITION
        self.ssm["selection"] = np.eye(4)
        first = y[np.isfinite(y)][0]
        self.ssm.initialize_known(np.array([first, 0.0, 0.0, 0.0]), np.diag(P0))

    @property
    def start_params(self):
        return np.array([0.02, 0.001, 0.01, 0.25])

    def transform_params(self, params):
        return np.exp(params)

    def untransform_params(self, params):
        return np.log(params)

    def update(self, params, **kwargs):
        params = super().update(params, **kwargs)
        self["state_cov"] = np.diag([params[0], params[1], params[2], params[2]])
        self["obs_cov", 0, 0] = params[3]
        return params


def standardise(risk_series: np.ndarray):
    """Logit + robust standardisation of one risk series (training window only)."""
    risk = np.clip(np.asarray(risk_series, dtype=float), 1e-4, 1 - 1e-4)
    finite = np.isfinite(risk_series)
    z = np.full(risk.shape, np.nan)
    z[finite] = np.log(risk[finite] / (1 - risk[finite]))
    center = np.nanmedian(z)
    scale = 1.4826 * np.nanmedian(np.abs(z - center))
    if not np.isfinite(scale) or scale <= 0:
        scale = 1.0
    return (z - center) / scale, float(center), float(scale)


def fit_pooled(
    risk_pixels: np.ndarray,
    months: np.ndarray,
    *,
    n_train: int = 96,
    fit_r: bool = False,
    r_fixed: float = 0.25,
    min_observations: int = 36,
) -> dict:
    """Maximise summed log-likelihood over sampled pixels for one shared theta.

    ``risk_pixels`` shape (n_pixels, n_months) starting January 2016.
    Only the first ``n_train`` months enter fitting and standardisation.
    """
    risk_pixels = np.asarray(risk_pixels, dtype=float)
    months = np.asarray(months)
    if risk_pixels.ndim != 2 or risk_pixels.shape[1] != months.size:
        raise ValueError("risk_pixels must be (n_pixels, n_months) aligned with months")
    if not 12 <= n_train <= risk_pixels.shape[1]:
        raise ValueError("n_train must lie within the series length")

    models = []
    for row in risk_pixels:
        train = row[:n_train]
        if np.isfinite(train).sum() < min_observations:
            continue
        y, _, _ = standardise(train)
        models.append(SeasonalLLT(y, months[:n_train]))
    if not models:
        raise ValueError("no sampled pixels have enough training observations")

    def unpack(log_params):
        values = np.exp(log_params)
        if fit_r:
            return values
        return np.append(values, r_fixed)

    def nll(log_params):
        params = unpack(log_params)
        return -float(sum(model.loglike(params) for model in models))

    start = [0.02, 0.001, 0.01] + ([r_fixed] if fit_r else [])
    result = minimize(
        nll,
        np.log(start),
        method="L-BFGS-B",
        bounds=[(-12.0, 0.0)] * len(start),
    )
    params = unpack(result.x)
    return {
        "q_level": float(params[0]),
        "q_trend": float(params[1]),
        "q_seas": float(params[2]),
        "r": float(params[3]),
        "nll": float(result.fun),
        "n_pixels": len(models),
        "n_train": int(n_train),
        "fit_r": bool(fit_r),
        "success": bool(result.success),
        "message": str(result.message),
    }
