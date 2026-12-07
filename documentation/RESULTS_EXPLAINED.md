# Results and interpretation

## What the model predicts

The project uses 191,376 hourly grid estimates from the Open-Meteo historical archive. We grouped them into 7,974 GMT dates. A positive label means the grid's total estimated new snowfall tagged to that date was greater than zero centimeters. The archive contains 643 such dates (8.06%). Existing snow on the ground is a separate quantity. The local station records help compare temperature, humidity and precipitation. Five published DGM-attributed heights show event-date coincidence and offer no continuous snowfall classification record.

For a prediction for date d, think of the clock as 23:59 GMT on day d−1. Our inputs end on d−1. We use yesterday's temperatures, humidity, wet-bulb, pressure, clouds, precipitation, wind and modeled snowfall indicator, plus two summaries across the last three days. Two calendar functions encode the target month. A real forecasting service would need timestamps proving that all these inputs were released by then. Our experiment uses the archived history.

The training period from 2005–2020 provided 481 positive examples across many winters. The 2021–2023 validation period had 71 positives and was used to choose models and thresholds. The 2024–October 2026 test set contained 91 positives in 1,035 days. We did not refit or choose settings after seeing the test scores.

## How the models and scores work

**Logistic regression** computes a weighted sum of standardized weather inputs and sends it through an S-shaped function to obtain a probability between zero and one. A term with a larger coefficient shifts the log-odds more for a one-standard-deviation change, holding the other terms fixed. The coefficient may describe the model's association with a correlated predictor. L2 regularization limits overly large coefficients. Validation selected unweighted logistic regression with C = 10 and a decision cutoff of 0.17.

**Random forest** builds many decision trees. A tree asks questions such as whether yesterday's pressure is below a learned value. Each tree uses a resampled training set and considers a random group of predictors at each split. It returns a positive-class proportion from the leaf reached by the day's weather. The forest averages those probabilities. Validation selected 300 trees, maximum depth 12, a minimum leaf size of five bootstrap rows, no class weighting, and an alert cutoff of 0.30.

**Accuracy** is the fraction of all correct decisions. Always saying “no snowfall” yields 91.21% test accuracy and zero snowfall detections. **Recall** asks what share of snowfall days were caught. **Precision** asks what share of alerts coincided with snowfall. **F1** summarizes the precision and recall trade-off. Higher F1 is better. **Specificity** is the share of no-snow days correctly left unalerted, and **balanced accuracy** averages recall and specificity. **Average precision (AP)** summarizes the precision–recall curve over many cutoffs. **ROC-AUC** measures how well scores rank positives above negatives. **Brier score** is the mean squared distance between each predicted probability and its binary outcome. Lower Brier is better.

| Model | True positives | False alerts | Misses | Precision | Recall | F1 | AP | Brier |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Always no snowfall | 0 | 0 | 91 | Undefined | 0.000 | 0.000 | 0.0879 | 0.0879 |
| Training frequency | 0 | 0 | 91 | Undefined | 0.000 | 0.000 | 0.0879 | 0.0802 |
| Monthly frequency | 63 | 208 | 28 | 0.232 | 0.692 | 0.348 | 0.2178 | 0.0723 |
| Prior-day persistence | 46 | 45 | 45 | 0.505 | 0.505 | 0.505 | 0.2990 | 0.0637 |
| Logistic regression | 69 | 72 | 22 | 0.489 | 0.758 | 0.595 | 0.6358 | 0.0496 |
| Random forest | 56 | 45 | 35 | 0.554 | 0.615 | 0.583 | 0.6418 | 0.0488 |

The forest had the lowest Brier and highest AP, ROC-AUC and accuracy. Logistic regression had the highest recall, balanced accuracy and F1. The forest's Brier advantage over logistic regression was about 0.0008, with a paired block interval from −0.0046 to 0.0038 for forest minus logistic. The intervals for logistic and forest minus persistence were −0.0255 to −0.0048 and −0.0249 to −0.0064. Both learners improved on monthly climatology and persistence, while the probability ranking between the two learners was less certain. [Test scores](../results/metrics/test_metrics.csv) · [Paired block intervals](../results/metrics/paired_brier_blocks.csv)

Read each confusion matrix with modeled outcomes on the rows and thresholded decisions on the columns. The logistic matrix has 872 true negatives, 72 false positives, 22 false negatives, and 69 true positives. The forest has 899, 45, 35, and 56, respectively. At the selected cutoffs, logistic regression trades more false alerts for fewer missed snow days. The no-snow and overall-rate baselines issue zero alerts and therefore have undefined precision, even though their probability scores differ. [Confusion matrices](../results/figures/confusion_matrices.pdf)

| Test period | Snow days | Logistic AP / Brier | Forest AP / Brier | Monthly AP / Brier |
| --- | ---: | ---: | ---: | ---: |
| 2024 | 19 | 0.410 / 0.040 | 0.555 / 0.034 | 0.096 / 0.052 |
| 2025 | 39 | 0.653 / 0.061 | 0.599 / 0.062 | 0.222 / 0.088 |
| Jan–Oct 2026 | 33 | 0.764 / 0.047 | 0.747 / 0.050 | 0.425 / 0.077 |

Both models beat monthly climatology by Brier and AP in every test year. Ranking between the two learners varied. Rescoring through 26 August 2026 retained all 91 positives and omitted 66 negatives. Logistic and forest Brier were 0.0530 and 0.0521 on the shorter endpoint, with AP of 0.6359 and 0.6418. These evaluations used the same probabilities and thresholds. [Test scores by period](../results/metrics/test_by_period.csv)

## What each paper figure shows

| Figure | How to read it |
|---|---|
| [1. Temperature density](../results/figures/temperature_density.pdf) | Bar areas represent fractions of days. The dashed normal curve matches the sample mean and spread for comparison. A nearly symmetric histogram alone does not show a normal distribution. |
| [2. Temperature CDF](../results/figures/temperature_ecdf.pdf) | Read the height at a chosen temperature to get the fraction of days at or below it. Around 2.08% of days had a mean of 0 °C or lower. |
| [3. Month rates](../results/figures/monthly_frequency.pdf) | Each bar divides the number of snowfall days in a month by the number of days available for that month. January is the highest. |
| [4. Correlation heatmap](../results/figures/correlation.pdf) | It shows same-day linear association and overlap among inputs. Strong temperature correlations explain why individual coefficients can be hard to isolate. |
| [5. Hourly station comparison](../results/figures/station_temperature.pdf) | A point is one paired timestamp. Points near the diagonal mean the grid and station temperature are similar. The comparison applies to temperature. |
| [6. Confusion matrices](../results/figures/confusion_matrices.pdf) | Rows are grid outcomes and columns are decisions. The lower-left cell is a missed snowfall day. The upper-right is a false alert. |
| [7. Precision–recall](../results/figures/precision_recall.pdf) | Higher precision at a given recall is better. The low horizontal line is the snowfall frequency in test. AP summarizes precision as recall increases. |
| [8. ROC](../results/figures/roc.pdf) | The vertical axis is recall and the horizontal axis is the false-positive rate. Better ranking generally stays above the diagonal. PR is especially informative here because positives are rare. |
| [9. Reliability](../results/figures/reliability.pdf) | For each bin compare mean predicted probability to the fraction of positive grid labels. Above the diagonal means underprediction in the bin. The forest's highest bin averaged 68.78% versus 81.25% observed grid frequency (26 positives in 32 days). |
| [10. Feature importance](../results/figures/feature_importance.pdf) | Each bar is the average Brier increase when one validation feature is shuffled. Prior-day surface pressure ranked highest, with mean increase 0.0056 over 30 permutations. Correlated predictors can substitute for one another or create unusual shuffled weather combinations. |
| [11. Winter probabilities](../results/figures/winter_probabilities.pdf) | The colored lines are daily scores and bottom marks are positive labels. Several snow sequences have elevated probabilities. Some isolated events have low scores. |
| [12. Monte Carlo](../results/figures/monte_carlo.pdf) | Bars count simulated totals. The dark range is the central 95% simulated interval. The dashed line marks the archive's total of 91. |

The supplemental Bernoulli chart visualizes class imbalance, the condition chart shows the large change when cold and humidity coincide, the correlation ranking sorts the same-day weather associations, and the workflow chart connects raw data, fitting and evaluation.

The paper's Section VII.C uses the phrase “held-out predictor importance.” Figure 10, its caption, and the implementation specify the **validation** set, which also served for model selection. The importance values describe model reliance on that set. The logistic wet-bulb coefficient corresponds to an odds multiplier of 0.216 per training standard deviation, holding other predictors fixed. Both forms of interpretation are sensitive to correlated weather predictors. [Forest permutation results](../results/tables/forest_permutation.csv) · [Logistic coefficients](../results/tables/logistic_coefficients.csv)

## What the simulation says

The forest was chosen for simulation by validation Brier. The experiment independently draws a binary outcome at each day's fixed probability, repeating the full set of draws 20,000 times. The simulated total averaged 83.94 days, with SD 6.99 and variance 48.87 days². The analytical mean and variance were 83.79 days and 48.98 days². The central range of 70–98 contains the 91 modeled test positives. This range describes counts under fixed probabilities and independent draws. It omits uncertainty in the fitted models, shared storms and error against snowfall measurements. A winter-planning exercise can use such a distribution to discuss reserve staffing while relying on official forecasts and road observations for decisions. [Simulation summary](../results/metrics/monte_carlo.json) · [Simulated counts](../results/metrics/monte_carlo_draws.csv)

## Likely professor questions

1. **What is the random variable?** S is 1 if the sum of estimated new snowfall on the GMT date exceeds zero and 0 otherwise. It is a Bernoulli variable for one date.
2. **Why use an any-positive threshold?** It preserves the original research label. The historical rate drops from 8.06% to 4.24% when we require at least 1 cm, so application choices about what counts as snow matter.
3. **How did you get 80.58%?** Among 381 dates that were both cold and humid, 307 had modeled snow. The direct fraction and Bayes' theorem give the same result. These are same-day conditions.
4. **What stops target leakage?** We lag each weather input before rolling. Changing all target-day and later values leaves that day's feature row unchanged. The target month is known ahead of time.
5. **Why do you use yesterday's snow?** It measures persistence. In the full archive 54.59% of days after a modeled snow day were positive. The baseline estimates that probability using training days only.
6. **Why use chronological splits?** Adjacent days share storms and seasonal context. Training in the past and testing later respects how the predictor would be used. The long training window also adds positive examples.
7. **How does logistic regression produce a probability?** It maps a weighted sum of predictors through a sigmoid. The weighted sum is the fitted log-odds.
8. **What does a forest predict?** A tree returns the positive-class fraction for cases like the current inputs in its leaf. A forest averages that value across trees.
9. **Why is the decision cutoff below 0.5?** Validation F1 rewarded catching positives at lower cutoffs. The cutoff controls a decision. Probabilities retain their original values.
10. **Which model should you call best?** The forest led Brier and AP on the full holdout. Logistic regression led F1 and recall at the fixed cutoffs. The two learned probabilities performed similarly in the paired uncertainty check.
11. **How can 91% accuracy be poor?** Most days are no-snow days. The always-no-snow model scored 91.21% accuracy while catching zero events.
12. **Can the grid–station temperature comparison validate snow labels?** It establishes temperature agreement at the matched times. Independent snowfall accuracy requires continuous matched observations of fresh snowfall.
13. **Why is the snowfall-day count Poisson-binomial?** Conditional on independent Bernoulli draws, the probabilities vary by day. A binomial count would require a common probability.
14. **Does the simulation guarantee the actual number of snow days?** It gives a conditional simulated range under fitted probabilities and independent draws. The archive comparison uses modeled labels and the daily series can have residual dependence.
15. **What evidence would you collect for operational use?** Continuous observed new snowfall with known intervals, archived inputs available at issue time, and a separately validated road-relevant alert threshold.
