"""Conditional Poisson-binomial simulation from fixed next-day probabilities."""
import numpy as np


def simulate(probabilities, seed=3303, replicates=20_000):
    p = np.asarray(probabilities, dtype=float)
    if p.ndim != 1 or not len(p) or not np.isfinite(p).all() or (p < 0).any() or (p > 1).any():
        raise ValueError("Expected a vector of finite probabilities in [0, 1]")
    if replicates < 2:
        raise ValueError("Expected at least two simulations")
    rng = np.random.default_rng(seed)
    counts = np.empty(replicates, dtype=np.int64)
    for offset in range(0, replicates, 1000):
        batch = counts[offset:offset + 1000]
        batch[:] = (rng.random((len(batch), len(p))) < p).sum(axis=1)
    low, high = np.quantile(counts, [.025, .975], method="inverted_cdf")
    summary = {
        "seed": seed, "replicates": replicates, "days": len(p),
        "analytical_mean": float(p.sum()),
        "analytical_variance": float((p * (1 - p)).sum()),
        "analytic_sd": float(np.sqrt((p * (1 - p)).sum())),
        "simulated_mean": float(counts.mean()),
        "simulated_variance": float(counts.var(ddof=1)),
        "simulated_sd": float(counts.std(ddof=1)),
        "lower": int(low), "upper": int(high),
    }
    return counts, summary
