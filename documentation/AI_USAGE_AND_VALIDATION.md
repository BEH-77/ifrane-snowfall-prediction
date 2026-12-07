# AI assistance and verification

Codex assisted with the dataset audit, implementation of statistics and classifiers, model evaluation, figures, Monte Carlo simulation, documentation and integration. The research question, original statistical methods and findings, team roles and reference list came from the supplied project material. Numerical results are derived from executed code and saved predictions rather than generated estimates.

Verification includes independent daily aggregation, chronological split boundaries, mutation tests for future-data leakage, training-only scaling, validation model selection, held-out scores reconstructed from saved predictions, model reloads and exact seeded Monte Carlo replay. See the [validation record](FINAL_VALIDATION_REPORT.md).

The reference outputs use the standalone NumPy backend. The optional scikit-learn implementation was not part of the original verified reference run. Its output must not be substituted for these metrics without documenting a separate experiment.

The authors remain responsible for the research interpretation and for verifying their contributions and references. Computational reproducibility does not establish independent snowfall accuracy, causal conclusions or operational forecasting performance.
