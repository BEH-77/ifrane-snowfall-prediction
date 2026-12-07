"""Train and select models using only the training and validation frames."""
import numpy as np
import pandas as pd

from .features import FEATURES, TARGET
from .metrics import probability_metrics, threshold_metrics


SEED = 3301
NAMES = {
    "no_snow": "No snowfall", "frequency": "Historical rate", "monthly": "Monthly rate",
    "persistence": "Persistence", "logistic": "Logistic regression", "forest": "Random forest",
}
CONFIGS = {
    "logistic": [
        {"C": 0.1, "class_weight": None},
        {"C": 1.0, "class_weight": None},
        {"C": 10.0, "class_weight": None},
        {"C": 0.1, "class_weight": "balanced"},
        {"C": 1.0, "class_weight": "balanced"},
    ],
    "forest": [
        {"n_estimators": 200, "max_depth": 5, "min_samples_leaf": 12, "class_weight": None},
        {"n_estimators": 300, "max_depth": 8, "min_samples_leaf": 8, "class_weight": None},
        {"n_estimators": 300, "max_depth": 12, "min_samples_leaf": 5, "class_weight": None},
        {"n_estimators": 300, "max_depth": 8, "min_samples_leaf": 8, "class_weight": "balanced"},
    ],
}


def new_estimator(kind, params, backend):
    if backend == "numpy":
        from .numpy_models import RandomForestClassifier, StandardizedLogistic

        if kind == "logistic":
            return StandardizedLogistic(**params)
        return RandomForestClassifier(random_state=SEED, **params)

    from sklearn.ensemble import RandomForestClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler

    if kind == "logistic":
        return Pipeline([
            ("scale", StandardScaler()),
            ("classifier", LogisticRegression(
                solver="lbfgs", max_iter=2000, random_state=SEED, **params
            )),
        ])
    return RandomForestClassifier(
        random_state=SEED, n_jobs=1, criterion="gini", max_features="sqrt", bootstrap=True, **params
    )


def train_baselines(train):
    return {
        "frequency": float(train[TARGET].mean()),
        "monthly": {int(k): float(v) for k, v in train.groupby(train.index.month)[TARGET].mean().items()},
        "persistence": {int(k): float(v) for k, v in train.groupby("lag1_snow")[TARGET].mean().items()},
    }


def predict(frame, baseline, trained):
    predictions = pd.DataFrame(index=frame.index)
    predictions["no_snow"] = 0.0
    predictions["frequency"] = baseline["frequency"]
    predictions["monthly"] = frame.index.month.map(baseline["monthly"])
    predictions["persistence"] = frame["lag1_snow"].map(baseline["persistence"])
    for kind, model in trained.items():
        predictions[kind] = model.predict_proba(frame[FEATURES])[:, 1]
    if not np.isfinite(predictions).all().all() or not predictions.ge(0).all().all() or not predictions.le(1).all().all():
        raise ValueError("All probabilities must be finite and within [0, 1]")
    return predictions


def choose_threshold(y, p):
    """Use maximum validation snowfall F1, breaking ties toward the higher cutoff."""
    grid = np.arange(5, 51, 1) / 100
    return float(max(grid, key=lambda t: (threshold_metrics(y, p, t)["f1"], t)))


def fit_and_select(train, validation, backend):
    """No argument or state connects model selection to the final test set."""
    candidates = []
    models, selected = {}, {}
    x_train, x_val = train[FEATURES], validation[FEATURES]
    y_train, y_val = train[TARGET], validation[TARGET]
    for kind, configurations in CONFIGS.items():
        fitted = []
        for number, params in enumerate(configurations, 1):
            model = new_estimator(kind, params, backend).fit(x_train, y_train)
            p = model.predict_proba(x_val)[:, 1]
            row = {"model": kind, "candidate": number, "parameters": params, **probability_metrics(y_val, p)}
            candidates.append(row)
            fitted.append((row, model))
        row, models[kind] = min(fitted, key=lambda pair: (pair[0]["brier"], pair[0]["candidate"]))
        selected[kind] = row
    baselines = train_baselines(train)
    probabilities = predict(validation, baselines, models)
    cutoffs = {
        kind: 0.5 if kind in ("no_snow", "frequency") else choose_threshold(y_val, probabilities[kind])
        for kind in probabilities
    }
    return models, baselines, selected, cutoffs, candidates, probabilities


def explain_models(models, validation):
    coef = models["logistic"].named_steps["classifier"].coef_[0]
    coefficients = pd.DataFrame(
        {"log_odds_per_sd": coef, "odds_ratio_per_sd": np.exp(coef)}, index=pd.Index(FEATURES, name="feature")
    )
    rng = np.random.default_rng(SEED)
    x = validation[FEATURES].to_numpy()
    y = validation[TARGET].to_numpy()
    model = models["forest"]

    def probabilities(values):
        frame = pd.DataFrame(values, columns=FEATURES)
        return model.predict_proba(frame)[:, 1]

    baseline = np.mean((probabilities(x) - y) ** 2)
    repeats = 30
    importance = np.empty((x.shape[1], repeats))
    for column in range(x.shape[1]):
        shuffled = np.repeat(x[None, :, :], repeats, axis=0)
        for row in shuffled:
            row[:, column] = rng.permutation(row[:, column])
        p = probabilities(shuffled.reshape(-1, x.shape[1])).reshape(repeats, -1)
        importance[column] = np.mean((p - y) ** 2, axis=1) - baseline
    importance_table = pd.DataFrame(
        {"brier_increase": importance.mean(axis=1), "permutation_sd": importance.std(axis=1)},
        index=pd.Index(FEATURES, name="feature"),
    ).sort_values("brier_increase", ascending=False)
    return coefficients, importance_table
