"""Threshold and probability scores, evaluation curves, and paired uncertainty."""
import numpy as np
import pandas as pd


def ranked_counts(y, p):
    order = np.argsort(-np.asarray(p), kind="stable")
    ordered = np.asarray(p)[order]
    end_of_tie = np.r_[np.flatnonzero(ordered[1:] != ordered[:-1]), len(order) - 1]
    tp = np.cumsum(np.asarray(y, dtype=int)[order])[end_of_tie]
    return tp, end_of_tie + 1 - tp


def probability_metrics(y, p):
    y, p = np.asarray(y), np.asarray(p)
    positives, negatives = int(y.sum()), int(len(y) - y.sum())
    auc, ap = None, None
    if positives and negatives:
        tp, fp = ranked_counts(y, p)
        tpr, fpr = np.r_[0., tp / positives], np.r_[0., fp / negatives]
        auc = float(np.trapezoid(tpr, fpr))
        ap = float(np.dot(np.diff(tpr), tp / (tp + fp)))
    return {"roc_auc": auc, "average_precision": ap, "brier": float(np.mean((p - y) ** 2))}


def safe_ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def threshold_metrics(y, p, threshold):
    y, alert = np.asarray(y, dtype=bool), np.asarray(p) >= threshold
    tn = int((~y & ~alert).sum())
    fp = int((~y & alert).sum())
    fn = int((y & ~alert).sum())
    tp = int((y & alert).sum())
    recall = safe_ratio(tp, tp + fn)
    specificity = safe_ratio(tn, tn + fp)
    return {
        "tn": tn, "fp": fp, "fn": fn, "tp": tp,
        "accuracy": safe_ratio(tn + tp, len(y)),
        "balanced_accuracy": (recall + specificity) / 2 if None not in (recall, specificity) else None,
        "precision": safe_ratio(tp, tp + fp),
        "recall": recall, "f1": safe_ratio(2 * tp, 2 * tp + fp + fn), "specificity": specificity,
    }


def score_predictions(y, probabilities, cutoffs):
    return pd.DataFrame(
        [{"model": model, "threshold": cutoffs[model], **threshold_metrics(y, p, cutoffs[model]),
          **probability_metrics(y, p), "mean_probability": p.mean()}
         for model, p in probabilities.items()]
    ).set_index("model")


def curves(y, probabilities):
    result = {}
    positives, negatives = int(y.sum()), int(len(y) - y.sum())
    for model, p in probabilities.items():
        tp, fp = ranked_counts(y, p)
        tpr, fpr = np.r_[0., tp / positives], np.r_[0., fp / negatives]
        precision = np.r_[1., tp / (tp + fp)]
        result[model] = {
            "pr": {"x": tpr[::-1].tolist(), "y": precision[::-1].tolist()},
            "roc": {"x": fpr.tolist(), "y": tpr.tolist()},
        }
    return result


def reliability(y, probabilities):
    y = np.asarray(y)
    edges = np.array([0., .05, .10, .20, .40, .60, 1.])
    rows = []
    for model, p in probabilities.items():
        p = p.to_numpy()
        membership = np.searchsorted(edges[1:-1], p, side="right")
        for i, (left, right) in enumerate(zip(edges[:-1], edges[1:])):
            in_bin = membership == i
            if in_bin.any():
                rows.append({
                    "model": model, "left": left, "right": right, "days": int(in_bin.sum()),
                    "snow_days": int(y[in_bin].sum()), "mean_p": p[in_bin].mean(), "event_rate": y[in_bin].mean(),
                })
    return pd.DataFrame(rows)


def paired_brier_intervals(y, probabilities, seed=3302, replicates=5000, block=28):
    """Resample paired losses in circular day blocks to preserve short serial dependence."""
    losses = (probabilities.to_numpy() - np.asarray(y)[:, None]) ** 2
    n = len(losses)
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, n, size=(replicates, (n + block - 1) // block))
    dates = ((starts[:, :, None] + np.arange(block)) % n).reshape(replicates, -1)[:, :n]
    estimates = losses[dates].mean(axis=1)
    rows = []
    for a, b in (("forest", "logistic"), ("logistic", "monthly"), ("forest", "monthly"),
                 ("logistic", "persistence"), ("forest", "persistence")):
        ai, bi = [probabilities.columns.get_loc(model) for model in (a, b)]
        low, high = np.quantile(estimates[:, ai] - estimates[:, bi], [.025, .975])
        rows.append({"model": a, "reference": b, "delta": losses[:, ai].mean() - losses[:, bi].mean(),
                     "lower": low, "upper": high, "replicates": replicates, "block_days": block, "seed": seed})
    return pd.DataFrame(rows)
