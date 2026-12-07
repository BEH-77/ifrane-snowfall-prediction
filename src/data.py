"""Read the four archived inputs and reproduce the historical statistics."""
import calendar
import hashlib
import re
from pathlib import Path

import numpy as np
import pandas as pd


UNITS = {
    "temperature_2m": "°C",
    "relative_humidity_2m": "%",
    "dew_point_2m": "°C",
    "precipitation": "mm",
    "rain": "mm",
    "snowfall": "cm",
    "snow_depth": "m",
    "surface_pressure": "hPa",
    "cloud_cover": "%",
    "wind_speed_10m": "km/h",
    "wind_speed_100m": "km/h",
    "wind_direction_100m": "°",
    "wind_direction_10m": "°",
    "cloud_cover_low": "%",
    "cloud_cover_mid": "%",
    "cloud_cover_high": "%",
    "wet_bulb_temperature_2m": "°C",
}
WEATHER = ["Tmean", "Tmin", "Tmax", "RH", "Td", "Tw", "P", "Pressure", "Cloud", "Wind"]


def discover_inputs(root, *, grid_only=False):
    patterns = {
        "grid": "open-meteo*.csv",
        "monthly": "Ifrane*60160*monthly*.csv",
        "hourly": "Ifrane*60160*hourly*.csv",
        "events": "Ifrane*DGM*events*.csv",
    }
    if grid_only:
        patterns = {"grid": patterns["grid"]}
    chosen = {}
    for kind, pattern in patterns.items():
        candidates = sorted(Path(root).glob(pattern))
        if not candidates:
            raise FileNotFoundError(f"No {kind} input matching {pattern} in {root}")
        digests = {hashlib.sha256(p.read_bytes()).hexdigest() for p in candidates}
        if len(digests) != 1:
            raise ValueError(f"Multiple distinct {kind} inputs: {candidates}")
        chosen[kind] = candidates[0]
    return chosen


def load_grid(path):
    meta = pd.read_csv(path, nrows=1).iloc[0].to_dict()
    if meta["utc_offset_seconds"] != 0 or meta["timezone"] not in ("GMT", "UTC"):
        raise ValueError("The archived grid export must be GMT/UTC with zero offset")
    raw = pd.read_csv(path, skiprows=3)
    if set(raw.columns) != {"time", *(f"{name} ({unit})" for name, unit in UNITS.items())}:
        raise ValueError("Unexpected weather columns or units")
    raw = raw.rename(columns=lambda col: re.sub(r" \([^()]+\)$", "", col))
    raw["time"] = pd.to_datetime(raw["time"], format="%Y-%m-%dT%H:%M", utc=True, errors="raise")
    raw = raw.set_index("time").sort_index()
    missing = raw.isna().sum()
    duplicates = int(raw.index.duplicated().sum())
    if raw.empty or raw.index.hasnans or missing.any() or duplicates or not np.isfinite(raw).all().all():
        raise ValueError(f"Invalid data: missing={missing[missing > 0].to_dict()}, duplicate timestamps={duplicates}")
    if not raw.index.equals(pd.date_range(raw.index[0], raw.index[-1], freq="h")):
        raise ValueError("The archive is not continuous at one-hour resolution")
    if not raw.index.equals(raw.index.floor("h")):
        raise ValueError("Expected timestamps aligned to the hour")
    range_checks = {
        col: (0, 100) for col, unit in UNITS.items() if unit == "%"
    }
    range_checks.update({col: (0, 360) for col, unit in UNITS.items() if unit == "°"})
    range_checks.update({col: (0, float("inf")) for col, unit in UNITS.items() if unit in ("km/h", "m", "mm", "cm")})
    range_checks.update({col: (-90, 60) for col, unit in UNITS.items() if unit == "°C"})
    range_checks["surface_pressure"] = (600, 1100)
    flags = {col: int((~raw[col].between(lo, hi)).sum()) for col, (lo, hi) in range_checks.items()}
    flags["rain_above_precipitation"] = int((raw["rain"] > raw["precipitation"] + 1e-8).sum())
    if any(flags.values()):
        raise ValueError(f"Potentially invalid readings: {flags}")
    audit = {
        "metadata": meta,
        "first": raw.index[0].isoformat(),
        "last": raw.index[-1].isoformat(),
        "hours": len(raw),
        "variables": len(raw.columns),
        "missing": {col: int(count) for col, count in missing.items()},
        "duplicate_timestamps": duplicates,
        "missing_hours": 0,
        "screening_flags": flags,
        "screening_limits": {col: [lo, hi if np.isfinite(hi) else None] for col, (lo, hi) in range_checks.items()},
        "ranges": {col: {"unit": UNITS[col], "min": float(raw[col].min()), "max": float(raw[col].max())} for col in raw},
        "snow_hours": int((raw["snowfall"] > 0).sum()),
    }
    return raw, audit


def daily_aggregate(hourly):
    groups = hourly.resample("D")
    if not groups.size().eq(24).all():
        raise ValueError("Each timestamp date must contain 24 hourly records")
    daily = groups.agg(
        Tmean=("temperature_2m", "mean"), Tmin=("temperature_2m", "min"),
        Tmax=("temperature_2m", "max"), RH=("relative_humidity_2m", "mean"),
        Td=("dew_point_2m", "mean"), Tw=("wet_bulb_temperature_2m", "mean"),
        P=("precipitation", "sum"), Pressure=("surface_pressure", "mean"),
        Cloud=("cloud_cover", "mean"), Wind=("wind_speed_10m", "mean"),
    )
    centi_cm = hourly["snowfall"] * 100
    if not np.allclose(centi_cm, np.rint(centi_cm), atol=1e-9, rtol=0):
        raise ValueError("Expected snowfall reported to hundredths of a centimeter")
    totals = centi_cm.round().astype("int64").resample("D").sum()
    daily["A"] = totals / 100
    daily["S"] = (totals > 0).astype("int8")
    daily.index.name = "date"
    return daily


def group_occurrence(data, key):
    rows = data.groupby(key)["S"].agg(days="size", snow_days="sum")
    return rows.assign(rate=rows["snow_days"] / rows["days"])


def historical(daily):
    prior = float(daily["S"].mean())
    cold, humid = daily["Tmin"].le(0), daily["RH"].ge(80)
    lag = daily.shift(1).iloc[1:]
    selections = {
        "Minimum temperature ≤ 0 °C": cold,
        "Mean RH ≥ 80%": humid,
        "Mean wet-bulb ≤ 0 °C": daily["Tw"].le(0),
        "Cold and humid": cold & humid,
        "November–April": daily.index.month.isin([11, 12, 1, 2, 3, 4]),
        "After a cold day": lag["Tmin"].le(0).reindex(daily.index, fill_value=False),
        "After a snowfall day": lag["S"].eq(1).reindex(daily.index, fill_value=False),
        "After a no-snowfall day": lag["S"].eq(0).reindex(daily.index, fill_value=False),
    }
    conditions = pd.DataFrame(
        [{"condition": name, "days": int(np.sum(mask)), "snow_days": int(daily.loc[mask, "S"].sum())}
         for name, mask in selections.items()]
    ).set_index("condition")
    conditions["rate"] = conditions["snow_days"] / conditions["days"]
    thresholds = pd.DataFrame(
        [(name, int(mask.sum()), float(mask.mean())) for name, mask in
         [("> 0", daily["A"] > 0), ("≥ 0.1", daily["A"] >= 0.1),
          ("≥ 0.5", daily["A"] >= 0.5), ("≥ 1.0", daily["A"] >= 1.0)]],
        columns=["threshold_cm", "snow_days", "rate"],
    ).set_index("threshold_cm")
    stats = daily[[*WEATHER, "A"]].agg(["mean", "var", "std", "min", "median", "max"]).T
    joint = int(daily.loc[cold & humid, "S"].sum())
    cold_humid = int((cold & humid).sum())
    positives = int(daily["S"].sum())
    negatives = len(daily) - positives
    likelihood = joint / positives
    false_likelihood = (cold_humid - joint) / negatives
    evidence = likelihood * prior + false_likelihood * (1 - prior)
    result = {
        "days": len(daily), "snow_days": positives, "no_snow_days": negatives,
        "prior": prior, "bernoulli_variance": prior * (1 - prior),
        "bernoulli_sd": np.sqrt(prior * (1 - prior)),
        "bayes": {
            "joint_days": joint, "cold_humid_days": cold_humid,
            "cold_humid_non_snow_days": cold_humid - joint,
            "likelihood": likelihood, "false_likelihood": false_likelihood,
            "evidence": evidence, "posterior": likelihood * prior / evidence,
        },
        "temperature_skew": float(daily["Tmean"].skew()),
        "temperature_ecdf": {str(c): float(daily["Tmean"].le(c).mean()) for c in (0, 5, 10)},
        "temperature_target_covariance": float(daily["Tmean"].cov(daily["S"])),
        "humidity_target_covariance": float(daily["RH"].cov(daily["S"])),
    }
    if not np.isclose(result["bayes"]["posterior"], conditions.loc["Cold and humid", "rate"]):
        raise AssertionError("Direct and Bayesian estimates disagree")
    recent = daily.loc["2022":]
    monthly = group_occurrence(daily, daily.index.month)
    monthly.index = pd.Index([calendar.month_abbr[i] for i in monthly.index], name="month")
    return result, {
        "descriptive": stats, "conditional": conditions, "threshold_sensitivity": thresholds,
        "monthly_frequency": monthly,
        "recent_years": group_occurrence(recent, recent.index.year).rename_axis("year"),
        "correlation": daily[[*WEATHER, "S"]].corr(),
    }


def paired_statistics(grid, station):
    pairs = pd.concat([grid.rename("grid"), station.rename("station")], axis=1).dropna()
    error = pairs["grid"] - pairs["station"]
    return len(pairs), error.mean(), error.abs().mean(), np.sqrt((error ** 2).mean()), pairs.corr().iloc[0, 1]


def compare_station(files, grid, daily):
    monthly = pd.read_csv(files["monthly"])
    monthly.index = pd.to_datetime(monthly[["year", "month"]].assign(day=1), utc=True)
    monthly_grid = daily.resample("MS").agg(Tmean=("Tmean", "mean"), P=("P", "sum"))
    monthly_pairs = monthly_grid.join(monthly, how="inner", validate="one_to_one")
    obs = pd.read_csv(files["hourly"])
    utc = pd.to_datetime(obs["Date"] + " " + obs["UTC time"], format="%d/%m/%Y %H:%M", utc=True)
    obs.index = utc
    obs["temp"] = pd.to_numeric(obs["Temp.(ºC)"], errors="coerce")
    obs["rh"] = pd.to_numeric(obs["Rel. Hum.(%)"].str.rstrip("%"), errors="coerce")
    hourly_pairs = grid[["temperature_2m", "relative_humidity_2m"]].join(
        obs[["temp", "rh"]], how="inner", validate="one_to_one"
    )
    event_rows = pd.read_csv(files["events"])
    events = event_rows.loc[
        event_rows["place"].eq("Ifrane (city)") & event_rows["metric"].eq("snow_height_reported")
    ].copy()
    events.index = pd.to_datetime(events["observation_date"], utc=True)
    events = events.join(daily[["A", "S"]])
    agreement = pd.DataFrame(
        [paired_statistics(monthly_pairs[g], monthly_pairs[s]) for g, s in
         [("Tmean", "mean_temperature_c"), ("P", "monthly_precipitation_mm")]]
        + [paired_statistics(hourly_pairs[g], hourly_pairs[s]) for g, s in
           [("temperature_2m", "temp"), ("relative_humidity_2m", "rh")]],
        columns=["pairs", "bias", "MAE", "RMSE", "r"],
        index=pd.Index(["Monthly temperature", "Monthly precipitation", "Hourly temperature", "Hourly RH"], name="variable"),
    )
    inventory = {
        "monthly_rows": len(monthly), "monthly_overlap": len(monthly_pairs),
        "hourly_rows": len(obs), "hourly_overlap": len(hourly_pairs),
        "events_rows": len(event_rows), "event_types": event_rows["metric"].value_counts().to_dict(),
        "city_height_rows": len(events), "city_height_positive_matches": int(events["S"].eq(1).sum()),
    }
    return inventory, agreement, hourly_pairs, events
