"""Diattang risk-score configuration over Toolkit forecast helpers."""

import xarray as xr
from soberana_toolkit.forecast.climatology import (
    comparison_metrics,
    precipitation_seasons,
    same_month_climatology,
    seasonal_risk_features,
)
from soberana_toolkit.forecast.score import fixed_bounds, weighted_index_score

# Direction: +1 means higher index value = higher risk, -1 means lower risk.
COMPONENT_DIRECTIONS = {"CRSI": -1, "SI3": 1, "BSI": 1, "NDMI": -1}
DEFAULT_WEIGHTS = {
    name: 1.0 / len(COMPONENT_DIRECTIONS) for name in COMPONENT_DIRECTIONS
}

__all__ = [
    "COMPONENT_DIRECTIONS",
    "DEFAULT_WEIGHTS",
    "comparison_metrics",
    "fixed_bounds",
    "monthly_risk",
    "precipitation_seasons",
    "same_month_climatology",
    "seasonal_risk_features",
]


def monthly_risk(
    arrays: dict[str, xr.DataArray],
    bounds: dict[str, tuple[float, float]],
    weights: dict[str, float] | None = None,
) -> xr.DataArray:
    """Diattang whole-scene monthly risk proxy from CRSI, SI3, BSI, and NDMI."""
    result = weighted_index_score(arrays, COMPONENT_DIRECTIONS, bounds, weights)
    result.attrs.update(
        {
            "long_name": "whole-scene monthly salinity-risk proxy score",
            "description": (
                "Weighted mean of direction-adjusted, fixed-bound scaled CRSI, SI3, BSI, "
                "and NDMI for the current month. Equal weights unless configured. "
                "Heuristic proxy, not measured EC/ECe or calibrated probability."
            ),
        }
    )
    return result
