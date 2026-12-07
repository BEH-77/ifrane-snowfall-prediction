# Final validation report

## Repository publication checks

The standalone checkout was verified from its own repository root using Python 3.12.14 and the pinned NumPy, pandas, ReportLab, and pypdf versions. The original 14-file SHA-256 manifest passed again. The committed Open-Meteo input is a byte-identical copy of its archived CSV.

| Check | Outcome |
| --- | --- |
| Public grid-only replay | The default command used the tracked grid. All 23 numerical and model files matched byte for byte. The grid audit also matched with the supplementary records excluded by design. |
| Full four-input replay | All 26 tracked reference files matched byte for byte, and a separate comparison reproduced the locally retained hourly station pairs. The replay used explicitly supplied archived CSVs. |
| Tests | All 13 tests passed with the bundled grid as input. The suite checks date boundaries, target-day and future-data mutations, training-only scaling, replayed scores, fitted model reloads, and exact simulation draws. |
| Research PDF | The separate full replay and rebuild produced the same SHA-256 as the original PDF, `c19aebade1ccc6ea2bfd01ac71345cbf84e866b5a41a0a4607f354fc764123ef`. All eight pages rendered. The delivery check verified manuscript values, all rows in 12 tables, 12 figures, all six equation numbers, 17 reference destinations, and A4 text bounds. |
| Standalone figures | All 16 saved vector figures matched rendered images from the full replay. All three README previews matched their source vectors at the preview resolution. |
| Links and publication inputs | All 85 relative Markdown links and embedded image paths resolved inside the repository. The publication files passed credential signature and size checks. |
| Terminology in the paper | The implementation computes forest permutation importance on validation, as the figure caption states. Section VII.C calls it “held-out predictor importance.” [Results explanation](RESULTS_EXPLAINED.md) |

[Replay commands and environment](REPRODUCIBILITY.md) · [Data access and redistribution](DATA_PROVENANCE.md)

The checks below record the original academic delivery.

## Source and analysis

| Check | Outcome |
|---|---|
| Original-file integrity | All 14 original CSVs, notebook, PDFs and screenshots matched the SHA-256 manifest taken before work. [Original checksum manifest](ORIGINAL_CHECKSUMS.sha256) |
| Source inventory | Original paper, notebook, both statistical PDF exports, four data files and six screenshots reviewed. No editable original, syllabus or standalone literature papers were present. |
| Raw archive | 191,376 GMT hours from 2005-01-01 00:00 to 2026-10-31 23:00. 17 weather fields, zero missing values, nonfinite values, duplicate timestamps, missing hours or physical-range flags. |
| Daily dataset and labels | 7,974 dates, all with 24 hours. Independent reshape-and-sum cross-check passed. 643 positives (8.06%). The 0.1, 0.5 and 1 cm sensitivity counts reproduce the notebook. |
| Statistical work | Same-day and prior-day probabilities, the direct and Bayes estimates, sample statistics and station comparisons reproduced. The independent test analysis uses prior-date features only. |
| Chronology | Training 5,841 days and 481 positives, validation 1,095 and 71, holdout 1,035 and 91. No overlap. Three initial dates lacked lag history. Earlier records may feed subsequent boundary days. |
| Leakage | All direct lag values matched prior dates. A test that changed all weather and labels on and after a target date left the features at and before that date identical. The scaler's observed sample count and fitted means matched training only. |
| Model selection | Every candidate actually fit and scored. Selection and thresholds were saved before final test evaluation. The two selected estimators reload and reproduce their predictions. |
| Metrics | All six baseline and learner probability series are finite and in [0,1]. Confusion cells and rates were reconstructed from saved scores, targets and cutoff rules. A separate hand-calculated tied-score example validated AP and ROC-AUC. Undefined precision is blank in the CSV and shown as an em dash in the paper. |
| Simulation | 20,000 fixed-seed runs. Resimulation from saved probabilities reproduced all draws exactly. The analytic and empirical moments agree within Monte Carlo variation. |
| Repeatability | An initial repeat was interrupted before saving results. A separate successful raw-to-results run reproduced all 27 saved numerical and model artifacts byte for byte. The output and replay directories were separate. Rebuilding the PDF from the replay produced the same SHA-256 digest as the delivered PDF. |
| Focused tests | 13 automated tests passed, spanning data checks, aggregation, leakage, temporal boundaries, train-only scaling, model selection, saved probabilities and models, metrics and simulation replay. |

## Manuscript and hard copy

- The rebuilt manuscript comprises eight A4 pages in two columns with the original title, research question, authors, supervisor, verified descriptive results and IEEE-style numbered references.
- It contains 12 vector figures, 12 tables, six numbered equations and 17 reference targets. Four additional standalone vector figures retain the original Bernoulli, conditional, correlation-ranking and workflow plot subjects.
- All pages rendered with Poppler. Visual review included every page and every standalone chart. Crowded heatmap labels, a wrapped probability-table heading and separated section headings were corrected in subsequent renders.
- `verify_delivery.py` checked the A4 media box and extracted text bounds, every generated numeric fact in the manuscript, all table rows, figure and equation numbering, all reference destinations and a fresh render of every page.
- The analysis and paper rebuild were executed with the preinstalled Python 3.12 scientific runtime. Reproduction commands and exact dependency versions are in the README. No physical print or submission was made.

## Unresolved issues

- The reported classifiers were trained and tested using the standalone NumPy implementation. scikit-learn was unavailable locally, the package index could not be reached inside the shell sandbox, automatic review rejected the unsandboxed download request, and the browser attachment required a network policy. The scikit-learn source path is present. Its numerical outputs remain unverified, so the paper, saved models and defense notes use the executed NumPy run.
- The data establish prediction performance on the supplied Open-Meteo grid labels. Station comparisons and sparse event coincidences provide no independent snowfall-classification reference series.
- Specific upstream model lineage, issue-time availability and archive revisions could not be verified from the export. The coverage sensitivity check through 26 August 2026 preserves all modeled test positives. The supplied date ranges were retained and separately labeled.
- The paired resampling intervals only approximate short serial dependence in a seasonal series. The simulation interval is conditional on fitted probabilities and independent Bernoulli draws. It excludes parameter uncertainty.
- Full texts of some related studies were unavailable through publisher access. The paper limits those citations to supported background and bibliographic claims. The local project does not include the course syllabus.

## Rubric alignment

- [x] **Real-life application (20 points)** — Introduction and discussion situate the work in Ifrane roads, tourism and winter planning. They explain false alarms, missed events and the need for separate operational evidence.
- [x] **Mathematical modeling (20 points)** — The paper integrates Bernoulli and binomial assumptions, Bayes, empirical distributions, covariance, logistic probabilities and a conditional snowfall-count distribution.
- [x] **AI and machine learning (25 points)** — Two fitted classifiers, four baselines, temporal validation and held-out scoring, reliability and interpretation are documented.
- [x] **Simulation and visualization (20 points)** — Seeded Monte Carlo, analytic moments, probability, error and interpretation plots verified from generated evidence.
- [x] **Teamwork and creativity (15 points)** — Malak's statistical work and Badreddine's computational component share one target definition. The hypothetical winter staffing interpretation, contributions and AI disclosures are included.

This checklist maps the deliverables to the rubric. It assigns no grade.
