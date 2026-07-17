"""Reusable functions for soil-moisture sensor data processing."""

from __future__ import annotations

from pathlib import Path
from typing import Mapping

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


DEFAULT_CALIBRATION = {
    "sensor_10cm_raw": {"slope": 0.000115, "intercept": -0.085},
    "sensor_30cm_raw": {"slope": 0.000110, "intercept": -0.075},
    "sensor_50cm_raw": {"slope": 0.000105, "intercept": -0.065},
}


def load_sensor_data(path: str | Path) -> pd.DataFrame:
    """Read the sample CSV, parse time, and return a sorted dataframe."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {path}")

    df = pd.read_csv(path)
    required = {
        "datetime",
        "sensor_10cm_raw",
        "sensor_30cm_raw",
        "sensor_50cm_raw",
        "temperature_c",
        "rainfall_mm",
    }
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    df["datetime"] = pd.to_datetime(df["datetime"], errors="coerce")
    df = df.dropna(subset=["datetime"]).sort_values("datetime").reset_index(drop=True)
    return df


def clean_raw_sensor(
    series: pd.Series,
    sentinel: float = 4094,
    minimum: float = 0,
    maximum: float = 4095,
) -> pd.Series:
    """Convert a raw sensor series to numeric and remove invalid values."""
    numeric = pd.to_numeric(series, errors="coerce")
    numeric = numeric.mask(numeric == sentinel)
    numeric = numeric.mask((numeric < minimum) | (numeric > maximum))
    return numeric


def calibrate_vwc(raw: pd.Series, slope: float, intercept: float) -> pd.Series:
    """Convert raw counts to volumetric water content (m3/m3)."""
    return raw * slope + intercept


def process_sensor_data(
    df: pd.DataFrame,
    calibration: Mapping[str, Mapping[str, float]] = DEFAULT_CALIBRATION,
    plausible_vwc_range: tuple[float, float] = (0.0, 0.65),
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Clean raw sensors, calibrate VWC, and return processed data and a QA report."""
    result = df.copy()
    qa_rows: list[dict[str, object]] = []

    for raw_col, coefficients in calibration.items():
        before_missing = int(result[raw_col].isna().sum())
        sentinel_count = int(pd.to_numeric(result[raw_col], errors="coerce").eq(4094).sum())

        cleaned = clean_raw_sensor(result[raw_col])
        vwc_col = raw_col.replace("_raw", "_vwc")
        result[vwc_col] = calibrate_vwc(cleaned, **coefficients)

        low, high = plausible_vwc_range
        implausible = (result[vwc_col] < low) | (result[vwc_col] > high)
        implausible_count = int(implausible.fillna(False).sum())
        result.loc[implausible, vwc_col] = np.nan

        qa_rows.append(
            {
                "sensor": raw_col,
                "original_missing": before_missing,
                "sentinel_values_removed": sentinel_count,
                "implausible_vwc_removed": implausible_count,
                "final_valid_vwc": int(result[vwc_col].notna().sum()),
            }
        )

    vwc_cols = [column for column in result.columns if column.endswith("_vwc")]
    result["shallow_mean_vwc"] = result[["sensor_10cm_vwc", "sensor_30cm_vwc"]].mean(axis=1)
    result["deep_mean_vwc"] = result["sensor_50cm_vwc"]
    result["all_depth_mean_vwc"] = result[vwc_cols].mean(axis=1)

    qa_report = pd.DataFrame(qa_rows)
    return result, qa_report


def temporal_summaries(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Calculate daily and monthly summaries."""
    indexed = df.set_index("datetime").sort_index()
    value_columns = [
        "sensor_10cm_vwc",
        "sensor_30cm_vwc",
        "sensor_50cm_vwc",
        "shallow_mean_vwc",
        "deep_mean_vwc",
        "all_depth_mean_vwc",
        "temperature_c",
        "rainfall_mm",
    ]

    daily = indexed[value_columns].resample("D").agg(
        {
            "sensor_10cm_vwc": "mean",
            "sensor_30cm_vwc": "mean",
            "sensor_50cm_vwc": "mean",
            "shallow_mean_vwc": "mean",
            "deep_mean_vwc": "mean",
            "all_depth_mean_vwc": "mean",
            "temperature_c": "mean",
            "rainfall_mm": "sum",
        }
    )

    monthly = indexed[value_columns].resample("MS").agg(
        {
            "sensor_10cm_vwc": ["min", "mean", "max"],
            "sensor_30cm_vwc": ["min", "mean", "max"],
            "sensor_50cm_vwc": ["min", "mean", "max"],
            "all_depth_mean_vwc": ["min", "mean", "max"],
            "temperature_c": "mean",
            "rainfall_mm": "sum",
        }
    )
    monthly.columns = [
        "_".join([part for part in column if part]).strip("_")
        for column in monthly.columns.to_flat_index()
    ]
    return daily, monthly


def correlation_summary(daily: pd.DataFrame) -> pd.DataFrame:
    """Calculate selected Pearson correlations from daily values."""
    pairs = [
        ("all_depth_mean_vwc", "rainfall_mm"),
        ("all_depth_mean_vwc", "temperature_c"),
        ("shallow_mean_vwc", "rainfall_mm"),
        ("deep_mean_vwc", "rainfall_mm"),
    ]
    rows = []
    for first, second in pairs:
        valid = daily[[first, second]].dropna()
        rows.append(
            {
                "variable_1": first,
                "variable_2": second,
                "method": "Pearson",
                "n": len(valid),
                "correlation": valid[first].corr(valid[second]),
            }
        )
    return pd.DataFrame(rows)


def create_figures(
    processed: pd.DataFrame,
    daily: pd.DataFrame,
    monthly: pd.DataFrame,
    figures_dir: str | Path,
) -> None:
    """Create three reproducible figures using matplotlib."""
    figures_dir = Path(figures_dir)
    figures_dir.mkdir(parents=True, exist_ok=True)

    plt.figure(figsize=(12, 5))
    for column in ["sensor_10cm_vwc", "sensor_30cm_vwc", "sensor_50cm_vwc"]:
        plt.plot(processed["datetime"], processed[column], label=column)
    plt.xlabel("Date")
    plt.ylabel("Volumetric water content (m3/m3)")
    plt.title("Calibrated soil moisture by sensor depth")
    plt.legend()
    plt.tight_layout()
    plt.savefig(figures_dir / "soil_moisture_timeseries.png", dpi=200)
    plt.close()

    fig, first_axis = plt.subplots(figsize=(12, 5))
    first_axis.plot(daily.index, daily["shallow_mean_vwc"], label="Shallow mean VWC")
    first_axis.plot(daily.index, daily["deep_mean_vwc"], label="Deep mean VWC")
    first_axis.set_xlabel("Date")
    first_axis.set_ylabel("Volumetric water content (m3/m3)")
    first_axis.legend(loc="upper left")

    second_axis = first_axis.twinx()
    second_axis.bar(daily.index, daily["rainfall_mm"], alpha=0.3)
    second_axis.set_ylabel("Daily rainfall (mm)")
    first_axis.set_title("Daily soil moisture response to rainfall")
    fig.tight_layout()
    fig.savefig(figures_dir / "daily_moisture_rainfall.png", dpi=200)
    plt.close(fig)

    plt.figure(figsize=(9, 5))
    plt.plot(
        monthly.index,
        monthly["all_depth_mean_vwc_mean"],
        marker="o",
        label="Monthly mean VWC",
    )
    plt.fill_between(
        monthly.index,
        monthly["all_depth_mean_vwc_min"],
        monthly["all_depth_mean_vwc_max"],
        alpha=0.2,
        label="Monthly min-max range",
    )
    plt.xlabel("Month")
    plt.ylabel("Volumetric water content (m3/m3)")
    plt.title("Monthly soil-moisture summary")
    plt.legend()
    plt.tight_layout()
    plt.savefig(figures_dir / "monthly_soil_moisture_summary.png", dpi=200)
    plt.close()
