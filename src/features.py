"""Construct a strictly past-only design matrix and fixed chronological splits."""
import numpy as np
import pandas as pd


LAGGED = {
    "Tmin": "lag1_tmin", "Tmax": "lag1_tmax", "RH": "lag1_rh",
    "Tw": "lag1_wet_bulb", "P": "lag1_precip", "Pressure": "lag1_pressure",
    "Cloud": "lag1_cloud", "Wind": "lag1_wind", "S": "lag1_snow",
}
FEATURE_LABELS = {
    "lag1_tmin": "Prior-day minimum temperature", "lag1_tmax": "Prior-day maximum temperature",
    "lag1_rh": "Prior-day relative humidity", "lag1_wet_bulb": "Prior-day wet-bulb temperature",
    "lag1_precip": "Prior-day total precipitation", "lag1_pressure": "Prior-day surface pressure",
    "lag1_cloud": "Prior-day cloud cover", "lag1_wind": "Prior-day wind speed",
    "lag1_snow": "Prior-day snowfall indicator",
    "lag3_tmean": "Last 3 days mean temperature", "lag3_precip": "Last 3 days total precipitation",
    "month_sin": "Calendar month sine", "month_cos": "Calendar month cosine",
}
FEATURES = list(FEATURE_LABELS)
TARGET = "S"
SPLIT_DATES = {
    "train": ("2005-01-01", "2020-12-31"),
    "validation": ("2021-01-01", "2023-12-31"),
    "test": ("2024-01-01", "2026-10-31"),
}


def make_features(daily):
    expected = pd.date_range(daily.index[0], daily.index[-1], freq="D", tz="UTC")
    if not daily.index.equals(expected):
        raise ValueError("Lagging requires consecutive UTC dates")
    lag = daily.shift(1)
    features = lag[list(LAGGED)].rename(columns=LAGGED)
    features["lag3_tmean"] = lag["Tmean"].rolling(3, min_periods=3).mean()
    features["lag3_precip"] = lag["P"].rolling(3, min_periods=3).sum()
    month = 2 * np.pi * (daily.index.month - 1) / 12
    features["month_sin"] = np.sin(month)
    features["month_cos"] = np.cos(month)
    features[TARGET] = daily[TARGET]
    # The first three days lack complete lagged history.
    usable = features.iloc[3:].copy()
    if usable.isna().any().any():
        raise ValueError("A date after the three-day startup has missing features")
    return usable


def split_dates(features):
    return {key: features.loc[first:last] for key, (first, last) in SPLIT_DATES.items()}
