"""Run the reproducible analysis against the archived CSV inputs."""
import argparse
import hashlib
import json
import platform
import pickle
from importlib.metadata import version
from pathlib import Path

import pandas as pd

from src.data import compare_station, daily_aggregate, discover_inputs, historical, load_grid
from src.features import FEATURES, TARGET, make_features, split_dates


HERE = Path(__file__).resolve().parent


def save_json(path, payload):
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def run(inputs, output, backend, *, grid_only=False):
    from src.figures import save_figures
    from src.metrics import curves, paired_brier_intervals, reliability, score_predictions
    from src.models import NAMES, SEED, explain_models, fit_and_select, predict
    from src.monte_carlo import simulate

    if grid_only and output.resolve() == HERE:
        raise ValueError("Use a separate output directory for a grid-only replay")
    files = discover_inputs(inputs, grid_only=grid_only)

    processed = output / "data" / "processed"
    metrics = output / "results" / "metrics"
    tables = output / "results" / "tables"
    artifacts = output / "results" / "models"
    for folder in (processed, metrics, tables, artifacts):
        folder.mkdir(parents=True, exist_ok=True)

    hourly, quality = load_grid(files["grid"])
    daily = daily_aggregate(hourly)
    splits = split_dates(make_features(daily))

    # The two frames below are the sole inputs to every model/threshold choice.
    train, validation = splits["train"], splits["validation"]
    models, baselines, selected, cutoffs, candidates, val_prob = fit_and_select(train, validation, backend)
    champion = min(selected, key=lambda model: selected[model]["brier"])
    coefficients, importance = explain_models(models, validation)
    save_json(metrics / "selection.json", {
        "seed": SEED, "features": FEATURES, "names": NAMES, "backend": backend,
        "configuration_rule": "Minimum validation Brier score within each family",
        "simulation_model_rule": "Lowest validation Brier among the two selected ML models",
        "simulation_model": champion, "selected": selected, "candidates": candidates,
        "baselines": baselines, "cutoffs": cutoffs, "calibration": "Unadjusted probabilities",
        "threshold_rule": "Highest threshold in 0.05 to 0.50 by 0.01 maximizing validation F1; 0.50 for constant baselines",
    })
    score_predictions(validation[TARGET], val_prob, cutoffs).to_csv(metrics / "validation_metrics.csv")
    val_prob.assign(S=validation[TARGET]).to_csv(metrics / "validation_predictions.csv")
    coefficients.to_csv(tables / "logistic_coefficients.csv")
    importance.to_csv(tables / "forest_permutation.csv")
    for name, model in models.items():
        with (artifacts / f"{name}.pkl").open("wb") as handle:
            pickle.dump({"estimator": model, "features": FEATURES, "threshold": cutoffs[name]}, handle)

    # Final test is scored only after the complete selection record has been written.
    test = splits["test"]
    y, prob = test[TARGET], predict(test, baselines, models)
    score_predictions(y, prob, cutoffs).to_csv(metrics / "test_metrics.csv")
    pred = prob.assign(S=y)
    for model, threshold in cutoffs.items():
        pred[f"decision_{model}"] = prob[model].ge(threshold).astype("int8")
    pred.to_csv(metrics / "test_predictions.csv")
    save_json(metrics / "curves.json", curves(y, prob))
    reliability(y, prob).to_csv(metrics / "reliability.csv", index=False)
    paired_brier_intervals(y, prob).to_csv(metrics / "paired_brier_blocks.csv", index=False)

    periods = {str(year): test.loc[str(year)] for year in (2024, 2025, 2026)}
    periods["through_2026-08-26"] = test.loc[:"2026-08-26"]
    years = []
    for period, rows in periods.items():
        frame = score_predictions(rows[TARGET], prob.loc[rows.index], cutoffs).reset_index()
        years.append(frame.assign(period=period, days=len(rows), snow_days=int(rows[TARGET].sum())))
    pd.concat(years, ignore_index=True).to_csv(metrics / "test_by_period.csv", index=False)

    counts, simulation = simulate(prob[champion])
    simulation.update(model=champion, modeled_count=int(y.sum()))
    save_json(metrics / "monte_carlo.json", simulation)
    pd.DataFrame({"simulated_snowfall_days": counts}).rename_axis("replicate").to_csv(
        metrics / "monte_carlo_draws.csv"
    )

    summary, historical_tables = historical(daily)
    daily.to_csv(processed / "daily.csv")
    split_rows = [
        {"split": key, "start": rows.index[0].date().isoformat(), "end": rows.index[-1].date().isoformat(),
         "days": len(rows), "snow_days": int(rows[TARGET].sum()), "rate": float(rows[TARGET].mean())}
        for key, rows in splits.items()
    ]
    pd.DataFrame(split_rows).to_csv(tables / "splits.csv", index=False)
    for name, frame in historical_tables.items():
        frame.to_csv(tables / f"{name}.csv")
    supplement = {}
    if not grid_only:
        supplementary, agreement, hourly_pairs, events = compare_station(files, hourly, daily)
        agreement.to_csv(tables / "station_agreement.csv")
        events.to_csv(tables / "dgm_city_snow.csv", index=False)
        hourly_pairs.to_csv(tables / "station_hourly_pairs.csv")
        supplement["supplementary"] = supplementary
    save_json(metrics / "data_audit.json", {
        "files": {key: {"name": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
                  for key, p in files.items()},
        "grid": quality, "historical": summary, **supplement,
        "versions": {"python": platform.python_version(), **{
            name: version(name) for name in (["numpy", "pandas", "reportlab"]
                                            + (["scikit-learn", "scipy"] if backend == "sklearn" else []))
        }},
    })
    save_figures(output, include_station=not grid_only)
    print(pd.read_csv(metrics / "test_metrics.csv").round(4).to_string(index=False))
    print(json.dumps(simulation, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path,
                        help="Directory containing the four archived CSVs for a full replay")
    parser.add_argument("--output", type=Path, help="Root for generated results (default: replay/grid or replay/full)")
    parser.add_argument("--backend", choices=("sklearn", "numpy"), default="numpy",
                        help="Use scikit-learn or the standalone NumPy implementation")
    parser.add_argument("--grid-only", action="store_true",
                        help="Use only the grid CSV, even when --inputs is supplied")
    args = parser.parse_args()
    grid_only = args.grid_only or args.inputs is None
    inputs = args.inputs or HERE / "data" / "raw"
    output = args.output or HERE / "replay" / ("grid" if grid_only else "full")
    run(inputs, output, args.backend, grid_only=grid_only)
