# Methodology

## Probability and exploratory analysis

For a timestamp date $d$, let $a_{d,h}$ be the estimated fresh snowfall in cm tagged to hour $h$. Under the archive's GMT timestamp convention,

$$
A_d = \sum_{h=0}^{23} a_{d,h}, \qquad S_d = \mathbf{1}\{A_d > 0\}.
$$

For a single day modeled as a Bernoulli variable with event probability $p$, $E[S]=p$ and $\operatorname{Var}(S)=p(1-p)$. The empirical estimate $\hat p=\sum_d S_d/n$ equals $643/7{,}974=0.08064$, with plug-in variance 0.07413 and standard deviation 0.27228. A sum of independent Bernoulli trials with a shared probability would be binomial. In this archive, seasonality and persistence challenge both assumptions.

Let $B$ be the same-day condition of minimum temperature at most 0 °C and mean relative humidity at least 80%. The direct conditional frequency is $307/381$. Bayes' theorem gives the same answer from the prior and two likelihoods,

$$
\widehat P(S=1\mid B)=
\frac{\widehat P(B\mid S=1)\widehat P(S=1)}
{\widehat P(B\mid S=1)\widehat P(S=1)+\widehat P(B\mid S=0)\widehat P(S=0)}
=\frac{307}{381}.
$$

The likelihoods are $307/643$ and $74/7{,}331$. The combined same-day condition describes an association. Separate lagged conditions estimate occurrence after a cold day or a snow day. The historical tables also count occurrences at 0.1, 0.5, and 1 cm, illustrating sensitivity to the event definition.

For daily mean temperature $T$, the empirical CDF $\widehat F(t)=n^{-1}\sum_i \mathbf{1}\{T_i\le t\}$ estimates the share of days at or below $t$. The histogram uses a normal reference with the sample mean and standard deviation for comparison. Sample variance and covariance use the $n-1$ denominator. Pearson's $r$ divides sample covariance by the product of sample standard deviations. Against a binary label this yields the point-biserial correlation. The analysis excludes the snowfall amount defining $S$ from this correlation matrix. [Historical tables](../results/tables/) · [Data and aggregation](DATA_PROVENANCE.md)

## Prediction target and availability

At the nominal end of GMT day d−1 (23:59), estimate the probability that the modeled snowfall sum tagged to day d exceeds zero. The experiment grants access to earlier archive timestamps, including the prior-day modeled snowfall indicator. Actual delivery latency for these historical products was unknown. The labels and predictors come from the same gridded source.

Each row has nine previous-day predictors (minimum and maximum temperature, mean humidity, wet-bulb, pressure, cloud and 10 m wind, precipitation total and snowfall indicator). Two features summarize days d−3 through d−1 (mean air temperature and total precipitation). Two encode the target calendar month using sine and cosine. Weather values shift by one day before trailing rolling calculations. Exclude the first three days. Standardize only within logistic fitting with training means and population SDs; the forest uses the original units. Use chronological targets and permit history across boundaries.

| Split | Eligible GMT dates | Days | Snow days |
|---|---|---:|---:|
| Training | 2005-01-04 to 2020-12-31 | 5,841 | 481 |
| Validation | 2021-01-01 to 2023-12-31 | 1,095 | 71 |
| Test | 2024-01-01 to 2026-10-31 | 1,035 | 91 |

The historical summaries span the full archive and describe it retrospectively. Only the training frame fits parameters and baselines. The selection function receives training and validation frames, then writes the selection record before test scoring. No parameters are refit during validation or test. Using an earlier test day's archived weather or label for the next day is part of the rolling design and assumes its availability. Automated tests check each lag, the split edges, and that changing weather and labels from a target date onward leaves the features at and before that date identical. [Feature construction](../src/features.py) · [Tests](../tests/test_pipeline.py)

## Fit and selection

Compare a zero model, a training-rate model, month-specific training rates, and two training-period transition rates conditional on the prior label. In the last case, the transition probabilities are approximately 0.0394 after no snowfall and 0.5613 after snowfall. These values are empirical estimates conditional on one lag.

For each logistic feature use $z_j=(x_j-\mu_j)/\sigma_j$, where the mean and population standard deviation come from training. The scale is set to one for a constant feature. The linear predictor $\eta=\beta_0+\sum_j\beta_j z_j$ is the log-odds and $p=(1+\exp(-\eta))^{-1}$. The objective is the weighted Bernoulli negative log-likelihood plus $\|\beta\|_2^2/(2C)$ for the slopes, with an unpenalized intercept. The NumPy implementation uses damped Newton steps. The alternative scikit-learn entry point uses a scaling pipeline and L-BFGS.

Training has 481 positives in 5,841 eligible dates (8.23%). Compare $C\in\{0.1,1,10\}$ without class weights and $C\in\{0.1,1\}$ with balanced weights. Balanced weighting gives each training row in class $s$ weight $n/(2n_s)$, increasing the influence of rare snow days. Validation selected the unweighted $C=10$ fit for the lowest probability error.

The forest grid uses 200/5/12, 300/8/8 and 300/12/5 unweighted, plus 300/8/8 with balanced weights, where the entries are tree count, maximum depth and minimum leaf size. Each tree draws a training bootstrap and considers three randomly chosen features at each node. It selects the greatest decrease in weighted Gini impurity, where the binary impurity is $2q(1-q)$ at positive fraction $q$. Leaf predictions are weighted positive fractions. The NumPy implementation counts duplicate bootstrap rows toward leaf size and stops a node when none of the chosen features has an improving split. The forest averages these probabilities. Validation selected the unweighted 300/12/5 fit. Seed 3301 controls the forests and feature permutations. [Candidate scores and chosen settings](../results/metrics/selection.json)

For each family, choose the lowest validation Brier loss, breaking exact ties by earlier configuration order. Store the winning estimators as fitted on training. Leave probabilities unadjusted given the validation sample of 71 positives. Report calibration with fixed bins [0,.05), [.05,.10), [.10,.20), [.20,.40), [.40,.60), and [.60,1]. For monthly, persistence and the two machine learners, choose the highest cutoff in {0.05, 0.06, …, 0.50} with maximal validation F1. Constant models use 0.50. Binary decisions use p ≥ cutoff.

## Evaluation

Evaluate all six models on the same eligible holdout. Precision is $TP/(TP+FP)$, recall is $TP/(TP+FN)$, and F1 is $2TP/(2TP+FP+FN)$. Specificity is $TN/(TN+FP)$ and balanced accuracy averages recall and specificity. Undefined ratios are blank in the CSV. With missed positives and zero alerts, F1 is zero and precision is undefined.

Average precision (AP) sums each recall increment multiplied by the precision at its endpoint, grouping tied scores. The precision–recall baseline for a constant score is the event prevalence. ROC-AUC uses trapezoids over false-positive and true-positive rates and gives half credit to tied positive–negative pairs. The Brier score $n^{-1}\sum_d(p_d-S_d)^2$ measures probability error. The reliability plot assesses calibration by comparing predicted probabilities and observed label rates within bins. The small number of positive cases limits interpretation, particularly for bins with few days, and Brier score also reflects discrimination. [Scoring implementation](../src/metrics.py) · [Results guide](RESULTS_EXPLAINED.md)

Use the same thresholds and probabilities for yearly and shorter endpoint checks. Compare Brier scores through paired circular block resampling of 28 consecutive target dates, with 5,000 replicates and seed 3302. This accounts for some dependence and preserves pairwise model comparisons. With a short held-out series and seasonal nonstationarity the intervals are approximate. They do not establish parameter or out-of-region uncertainty.

Logistic coefficients report log-odds change and odds multiplier per training SD, conditional on the other features. Permutation importance uses 30 shuffles per feature on the validation set and scores changes in Brier loss. The validation period also participated in configuration selection. Shuffling can disrupt serial and cross-variable structure and the resulting rankings do not establish causality.

## Monte Carlo

Select the model with the lowest validation Brier loss among the two chosen learners. Apply seed 3303 and generate 20,000 independent replicates. In each, draw one Bernoulli outcome per held-out day at its fixed estimated probability. Mean and variance under the conditional independence assumption are the sums of p and p(1−p). Since probabilities vary by date, the count is Poisson-binomial. Compute the central interval via the 2.5th and 97.5th inverse empirical CDF percentiles. Compare with the total of the modeled test labels.

In replicate $r$, let $U_{d,r}\sim\mathrm{Uniform}(0,1)$ independently and set $S_{d,r}=\mathbf{1}\{U_{d,r}<p_d\}$. Then $P(S_{d,r}=1\mid p_d)=p_d$. For $N_r=\sum_d S_{d,r}$, linearity of expectation gives the first sum below. Conditional independence sets all cross-day covariance terms to zero, giving the second sum.

$$
E[N_r\mid \mathbf p]=\sum_d p_d,\qquad
\operatorname{Var}(N_r\mid \mathbf p)=\sum_d p_d(1-p_d).
$$

Comparing simulated moments with these analytical values connects probability theory to a planning question about totals. The observed simulation error is the sampling variation of the Monte Carlo experiment under the fixed model.

Probabilities use actual prior archive dates at each rolling prediction. Holding those probabilities fixed while varying outcomes does not propagate the simulated snowfall state back into the next day's features. The result is an illustrative conditional distribution of counts. It excludes parameter uncertainty, error against independent measurements, and residual serial correlation.
