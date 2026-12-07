# Probabilistic Modeling and Machine Learning for Snowfall Prediction in Ifrane, Morocco

**Malak Eddaoudi and Badreddine El Habra**

MTH 3301 · Probability & Statistics for Engineers · Al Akhawayn University · Supervised by Dr. Lahcen Laayouni

[Methodology](documentation/METHODOLOGY.md) · [Results and figures](documentation/RESULTS_EXPLAINED.md) · [Reproduction guide](documentation/REPRODUCIBILITY.md)

> This repository documents the archived-data experiment and its reproducible software. The manuscript is being maintained separately and is not distributed here.

## Research question

To what extent can probabilistic modeling and machine learning algorithms predict snowfall occurrence in Ifrane, Morocco, using historical meteorological data?

Snowfall in the Middle Atlas can affect road access, winter tourism, and local preparedness. A day-ahead probability could help planners decide when to schedule inspections or prepare visitor communications. This retrospective study asks whether yesterday's weather improves predictions of **modeled new snowfall** over simple baselines. Applying those predictions to road safety would require timely inputs and independent observations of local hazards.

## Data and target

The primary [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) extract contains **191,376 hourly records** and 17 weather variables from **1 January 2005 through 31 October 2026**. The requested location was 33.5267° N, 5.1102° W. The returned grid point was 33.497364° N, 5.1237793° W at 1,648 m. These records are gridded historical estimates. Monthly JMA and hourly Infoclimat observations at Ifrane station 60160, plus published DGM-attributed events, provide supplementary comparisons.

The loader checks units, timestamps, completeness, and physical ranges before grouping 24 records by each displayed GMT date. It summarizes temperature, humidity, pressure, cloud cover, and wind, and sums precipitation and fresh snowfall. Let $A_d$ be summed fresh snowfall in centimeters for date $d$. The binary target is $S_d = \mathbf{1}\{A_d > 0\}$. Snow depth measures existing cover and is excluded from the label. The provider timestamps accumulations at the end of the preceding hour, so the midnight accumulation is assigned to the date shown. The [data guide](documentation/DATA_PROVENANCE.md) gives the exact inputs, units, missing-value rules, and acquisition options.

## Historical probability and exploratory analysis

- Snowfall occurred on **643 of 7,974** modeled days (**8.06%**). January had the highest rate (**24.19%**), and November–April averaged **15.77%**.
- When the same day's minimum temperature was at most 0 °C and mean humidity was at least 80%, **307 of 381** days were positive (**80.58%**). Counting directly and applying Bayes' theorem yield the same estimate. Both conditions describe the day being analyzed.
- The archive-wide occurrence rate was **54.59%** after a snow day and **3.98%** after a no-snow day. These rates motivate a persistence baseline fitted on training dates.
- Daily temperature is described by a histogram, a normal reference, and an empirical CDF. Pearson correlations describe same-day associations. Requiring at least 1 cm reduces the historical snowfall count from 643 to 338 days.

![Modeled snowfall rates by calendar month. January has the tallest bar at about 24%.](results/figures/monthly_frequency.png)

*Historical snowfall rates vary sharply by month. [Vector figure](results/figures/monthly_frequency.pdf)*

## Next-day experiment

The nominal prediction time for day $d$ is 23:59 GMT on day $d-1$. This is a retrospective prediction experiment, not a verified operational forecast. The 13 inputs are nine prior-day weather and snowfall features, two trailing three-day summaries of temperature and precipitation, and sine and cosine encodings of the target month. All weather features are shifted before rolling. The first three calendar days supply startup history. Earlier dates can supply inputs for later splits, and models remain fixed through validation and test.

| Split | Eligible GMT target dates | Days | Snow days |
| --- | --- | ---: | ---: |
| Train | 2005-01-04 to 2020-12-31 | 5,841 | 481 |
| Validation | 2021-01-01 to 2023-12-31 | 1,095 | 71 |
| Test | 2024-01-01 to 2026-10-31 | 1,035 | 91 |

Four baselines return zero, the overall training frequency, the target month's training frequency, or the training frequency conditional on yesterday's modeled class. **Logistic regression** fits an L2-regularized sigmoid to predictors standardized using training statistics. **Random forest** averages class probabilities from bootstrap-sampled classification trees with random feature subsets and weighted Gini splits.

The reference experiment and saved models use the standalone **NumPy** backend. Validation Brier score selected unweighted logistic regression with $C=10$ and an unweighted forest with 300 trees, maximum depth 12, and minimum leaf size 5. Validation F1 selected the decision cutoffs. Probability scores use the original, unadjusted probabilities. The [methodology](documentation/METHODOLOGY.md) explains the candidate grids, leakage controls, imbalance, and reliability analysis.

## Held-out results

| Model | Cutoff | Accuracy | Precision | Recall | F1 | ROC-AUC | AP | Brier ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Always no snow | 0.50 | 91.21% | — | 0.000 | 0.000 | 0.5000 | 0.0879 | 0.0879 |
| Training frequency | 0.50 | 91.21% | — | 0.000 | 0.000 | 0.5000 | 0.0879 | 0.0802 |
| Monthly climatology | 0.15 | 77.20% | 0.232 | 0.692 | 0.348 | 0.8146 | 0.2178 | 0.0723 |
| Prior-day persistence | 0.50 | 91.30% | 0.505 | 0.505 | 0.505 | 0.7289 | 0.2990 | 0.0637 |
| Logistic regression | 0.17 | 90.92% | 0.489 | **0.758** | **0.595** | 0.9430 | 0.6358 | 0.0496 |
| Random forest | 0.30 | **92.27%** | **0.554** | 0.615 | 0.583 | **0.9453** | **0.6418** | **0.0488** |

AP is average precision. Lower Brier is better. Precision is undefined when a model issues zero alerts. The [full test metrics](results/metrics/test_metrics.csv) include all confusion counts and additional scores.

Both learners improve probability accuracy and event ranking over monthly climatology and persistence. The forest leads on AP and Brier, but the paired block interval for forest minus logistic Brier spans zero (−0.0046 to 0.0038). Logistic regression detected **69 of 91** events with **72** false alerts. The forest detected **56** with **45** false alerts. The always-negative baseline reached **91.21%** accuracy while missing all 91 events, which shows why accuracy alone gives an incomplete picture.

![Precision–recall curves for the learners and the seasonal and persistence baselines.](results/figures/precision_recall.png)

*The dotted line marks the 8.79% test event rate. [Vector figure](results/figures/precision_recall.pdf) · [Confusion matrices](results/figures/confusion_matrices.pdf) · [Reliability](results/figures/reliability.pdf)*

## Monte Carlo simulation

The forest had the lower validation Brier score of the two learners and supplied one probability $p_d$ for each test day. In each of 20,000 replicates, independent Bernoulli draws at those fixed probabilities were summed. The resulting Poisson-binomial model has expectation $\sum_d p_d$ and variance $\sum_d p_d(1-p_d)$.

The analytical mean was **83.79** snowfall days. Simulations averaged **83.94** days with a standard deviation of **6.99** and a central 95% range of **70–98** days. The supplied grid labels yielded **91** days. The range describes a retrospective planning scenario conditional on the learned probabilities and independent draws. It omits model uncertainty and residual dependence between storm days.

![Histogram of simulated snowfall-day totals, with the modeled count of 91 marked by a dashed line.](results/figures/monte_carlo.png)

*[Vector figure](results/figures/monte_carlo.pdf) · [Simulation summary](results/metrics/monte_carlo.json)*

## Reproduce the core results

From the project root, use Python 3.12 and a POSIX shell. The archived grid needed for the models is included.

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1

replay_dir=$(mktemp -d)
python run.py --backend numpy --output "$replay_dir"
python -m unittest discover -s tests -v
python verify_delivery.py --grid-only --replay "$replay_dir"
```

Run `python run.py` to use the bundled grid and write to the ignored `replay/grid/` directory. The [reproduction guide](documentation/REPRODUCIBILITY.md) covers the full four-input run, numerical verification and optional scikit-learn implementation. Exact station and event snapshots are required for a full replay.

## Repository structure

| Path | Contents |
| --- | --- |
| [`data/raw/`](data/raw/) | Unchanged primary hourly Open-Meteo CSV |
| [`data/processed/`](data/processed/) | Daily grid data and binary label |
| [`src/`](src/), [`run.py`](run.py) | Aggregation, features, model fitting, evaluation, simulation, and figures |
| [`results/metrics/`](results/metrics/), [`results/tables/`](results/tables/) | Predictions, statistical summaries, model selection, and scores |
| [`results/models/`](results/models/), [`results/figures/`](results/figures/) | Fitted NumPy bundles and published plots |
| [`documentation/`](documentation/), [`tests/`](tests/) | Technical guides, validation evidence, and automated tests |

## Scientific limitations

Scores measure reproduction of one archived grid product at one location. The local temperature, precipitation, humidity, and sparse event comparisons cannot establish independent snowfall classification accuracy. The specific upstream models, archive revisions, and availability at issue time remain unverified. Rare events limit calibration and year-by-year comparisons. Nearby terrain, different accumulation thresholds, and changing seasons can affect transfer. The [results guide](documentation/RESULTS_EXPLAINED.md) explains the coverage sensitivity check and the assumptions behind the uncertainty estimates.

## Contributions, sources, and license

Malak Eddaoudi led dataset assembly, statistical analysis, probability modeling, and the initial manuscript. Badreddine El Habra led machine learning, computational evaluation, simulation, and final technical integration. Codex assisted with code and writing. Computations were checked against the supplied data, original statistical outputs, saved predictions, and tests. [Team contributions](documentation/TEAM_CONTRIBUTIONS.md) · [AI assistance and verification](documentation/AI_USAGE_AND_VALIDATION.md)

Weather data by [Open-Meteo](https://open-meteo.com/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The raw grid CSV is unchanged. The daily dataset and analysis are derived from it. Supplementary sources are JMA ClimatView, Infoclimat, and published DGM-attributed reports. Background literature includes Behrangi et al. on near-surface precipitation phase and Stauffer et al. on probabilistic snowfall in complex terrain. [Data credits and terms](documentation/DATA_PROVENANCE.md) · [References](documentation/REFERENCES.tsv)

The authors have not selected a project-wide license for the code. Public access does not itself grant redistribution rights to the code.
