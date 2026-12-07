# Computational validation record

The reference experiment uses the standalone NumPy backend, archived GMT grid data, and a fixed chronological split. The manuscript is maintained separately.

## Repository review

A fresh clone was checked in Python 3.12.16, NumPy 2.3.5, pandas 2.2.3 and ReportLab 4.4.9. The original reference run used Python 3.12.14 with the same direct scientific package versions.

| Check | Result |
|---|---|
| Raw archive and daily aggregation | 191,376 hours, 7,974 daily labels and 643 positives; archive SHA-256 and independent aggregation checked |
| Temporal split | 5,841 training, 1,095 validation and 1,035 test dates; 481, 71 and 91 positive labels, respectively |
| Automated tests | 17 passed (13 original and four new verifier checks), including target-day/future-data mutation, training-only scaling, saved predictions, model reload and simulation |
| Independent core replay | 13 reference files byte-identical; 10 numerically equivalent within absolute and relative tolerance 1e-12; grid audit matched apart from Python patch version |
| Relative documentation links | 80 checked, none broken |
| Public reference figures | All 16 standalone vector PDFs parsed as one-page files |
| Supplementary comparisons | Previously reproduced using four archived inputs; not repeated in this clone because the supplementary raw inputs are not distributed |

The earlier pinned environment reproduced all 23 core numerical/model outputs byte for byte. The fresh review did not modify any reference output or fitted model. The new verifier distinguishes exact byte matches from numerical equivalence and reports runtime metadata differences rather than hiding them.

## Limits of the evidence

- The target is estimated snowfall occurrence in the Open-Meteo archive, not an independently observed daily snow label.
- The archive's upstream model lineage, issue-time availability and revision history are unresolved.
- Observed temperature, humidity, precipitation and sparse reported snow heights do not establish snowfall-classification accuracy.
- The random forest slightly improves Brier score over logistic regression, but the paired interval spans zero.
- The Monte Carlo distribution is conditional on fixed fitted probabilities and independent daily Bernoulli draws; it does not account for parameter uncertainty or storm dependence.
- The alternative scikit-learn backend is not the reference experiment.

See [reproduction instructions](REPRODUCIBILITY.md), [methodology](METHODOLOGY.md) and [results interpretation](RESULTS_EXPLAINED.md).
