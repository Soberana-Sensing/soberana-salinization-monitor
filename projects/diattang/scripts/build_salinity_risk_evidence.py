"""Build trailing salinity-proxy evidence for browser risk-map composition.

Usage: python scripts/build_salinity_risk_evidence.py
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import rioxarray  # noqa: F401
import xarray as xr

from soberana_toolkit.classification.features import WindowSpec, trailing_features
from soberana_toolkit.classification.temporal import trailing_class_frequency
from soberana_toolkit.grid import load_grid

WINDOW_MONTHS = 24
MIN_VALID_MONTHS = 18


def build(derived: Path, output: Path, *, grid_name: str = "utm28_30m") -> Path:
    class_path = derived / "salinity_spectral_rules" / "class.nc"
    crsi_path = derived / "s2_l2a_monthly" / "CRSI.nc"
    with xr.open_dataset(class_path, decode_coords="all") as dataset:
        classes = dataset["class"].load()
    with xr.open_dataset(crsi_path, decode_coords="all") as dataset:
        crsi = dataset["CRSI"].load()
    indices = {}
    for name in ("NDVI", "BSI", "NDMI"):
        path = derived / "s2_l2a_monthly" / f"{name}.nc"
        with xr.open_dataset(path, decode_coords="all") as dataset:
            indices[name] = dataset[name].load()
    classes, crsi, ndvi, bsi, ndmi = xr.align(
        classes,
        crsi,
        indices["NDVI"],
        indices["BSI"],
        indices["NDMI"],
        join="exact",
    )
    index_valid = np.isfinite(ndvi) & np.isfinite(bsi) & np.isfinite(ndmi)

    saline_frequency = trailing_class_frequency(
        classes,
        class_code=2,
        window_months=WINDOW_MONTHS,
        min_valid_months=MIN_VALID_MONTHS,
        valid_mask=index_valid,
    ).rename("saline_frequency_24m")
    crsi_mean = trailing_features(
        crsi,
        WindowSpec(
            months=WINDOW_MONTHS,
            min_months=MIN_VALID_MONTHS,
            statistics=("mean",),
        ),
    )["CRSI_mean"]
    # Compare like-for-like: the first 23 partial windows are not 24-month summaries.
    full_window = xr.DataArray(
        np.arange(crsi_mean.sizes["t"]) >= WINDOW_MONTHS - 1,
        dims=("t",),
        coords={"t": crsi_mean["t"].values},
    )
    crsi_mean = crsi_mean.where(full_window).rename("crsi_mean_24m")

    grid = load_grid(grid_name, directory=Path("config/grids"))
    crs = crsi.rio.crs
    if crs is None or crs.to_string() != grid.crs_label:
        raise ValueError(f"{crsi_path}: CRS does not match {grid.name}")
    if not np.array_equal(saline_frequency["t"].values, crsi_mean["t"].values):
        raise ValueError("rule-frequency and CRSI feature months do not match")
    if not np.array_equal(saline_frequency["x"].values, crsi_mean["x"].values) or not np.array_equal(
        saline_frequency["y"].values, crsi_mean["y"].values
    ):
        raise ValueError("rule-frequency and CRSI feature grids do not match")

    times = saline_frequency["t"].values.astype("datetime64[D]")
    window = f"{times.min()} to {times.max()} (monthly)"
    saline_frequency.attrs.update(
        {
            "long_name": "SALINE proxy frequency over trailing 24 months",
            "units": "1",
            "description": (
                "Fraction of months with finite NDVI, BSI and NDMI that satisfy the SALINE "
                "threshold rule in the complete trailing 24-month window. Requires at least 18 "
                "valid index months. Unmatched rule classes count as non-SALINE; this is recurrence, "
                "not a calibrated probability."
            ),
        }
    )
    crsi_mean.attrs.update(
        {
            "long_name": "mean CRSI over trailing 24 months",
            "units": "1",
            "description": (
                "Causal mean CRSI for the complete 24-month window ending at this month, "
                "requiring at least 18 finite observations. Higher CRSI is associated with "
                "lower salinity in Scudiero et al. (2015); not locally calibrated."
            ),
        }
    )
    product = xr.Dataset(
        {
            "saline_frequency_24m": saline_frequency,
            "crsi_mean_24m": crsi_mean,
        },
        attrs={
            "name": "salinity_temporal_evidence",
            "title": "Trailing temporal evidence for exploratory salinity screening",
            "grid": grid.name,
            "grid_sha256": grid.sha256(),
            "source_window": window,
            "window_months": WINDOW_MONTHS,
            "min_valid_months": MIN_VALID_MONTHS,
            "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "usage": "analysis",
            "description": (
                "Time-resolved threshold-rule recurrence and CRSI summaries. Components are "
                "screening evidence, not calibrated salinity risk probabilities."
            ),
        },
    ).rio.write_crs(crs, grid_mapping_name="crs")

    output.parent.mkdir(parents=True, exist_ok=True)
    product.to_netcdf(
        output,
        encoding={
            name: {
                "zlib": True,
                "complevel": 4,
                "dtype": "float32",
                "grid_mapping": "crs",
            }
            for name in product.data_vars
        },
    )
    metadata = {
        "name": "salinity_temporal_evidence",
        "grid": grid.name,
        "grid_sha256": grid.sha256(),
        "crs": grid.crs_label,
        "resolution": grid.resolution,
        "time_start": str(times.min()),
        "time_end": str(times.max()),
        "source_window": window,
        "inputs": {
            str(class_path): "salinity proxy classes, 2016-01 to 2025-12",
            str(crsi_path): "monthly CRSI, 2016-01 to 2025-12",
            str(derived / "s2_l2a_monthly/NDVI.nc"): "monthly NDVI validity mask, 2016-01 to 2025-12",
            str(derived / "s2_l2a_monthly/BSI.nc"): "monthly BSI validity mask, 2016-01 to 2025-12",
            str(derived / "s2_l2a_monthly/NDMI.nc"): "monthly NDMI validity mask, 2016-01 to 2025-12",
        },
        "window_months": WINDOW_MONTHS,
        "min_valid_months": MIN_VALID_MONTHS,
        "validation": "not calibrated; no independent EC/ECe labels for Diattang",
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "outputs": [str(output)],
    }
    (output.parent / "run_metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n"
    )
    return output


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--derived", type=Path, default=Path("data/derived"))
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("data/derived/salinity_temporal_evidence/evidence.nc"),
    )
    parser.add_argument("--grid", default="utm28_30m")
    args = parser.parse_args(argv)
    output = build(args.derived, args.out, grid_name=args.grid)
    print(f"wrote {output}")


if __name__ == "__main__":
    main()
