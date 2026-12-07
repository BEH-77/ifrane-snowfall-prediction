import json
import pickle
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from src.data import daily_aggregate, discover_inputs, load_grid
from src.features import FEATURES, LAGGED, make_features, split_dates
from src.metrics import probability_metrics, score_predictions, threshold_metrics
from src.models import fit_and_select, predict
from src.monte_carlo import simulate


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"


class DataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.grid_path = discover_inputs(RAW, grid_only=True)["grid"]
        cls.hourly, cls.audit = load_grid(cls.grid_path)
        cls.daily = daily_aggregate(cls.hourly)
        cls.features = make_features(cls.daily)

    def test_archive_controls_and_independent_daily_aggregation(self):
        self.assertEqual(self.audit["hours"], 191_376)
        self.assertEqual(self.audit["variables"], 17)
        self.assertEqual(self.audit["duplicate_timestamps"], 0)
        self.assertEqual(sum(self.audit["missing"].values()), 0)
        self.assertEqual(len(self.daily), 7974)
        self.assertEqual(int(self.daily["S"].sum()), 643)
        hourly_snow = self.hourly["snowfall"].to_numpy().reshape(-1, 24)
        np.testing.assert_allclose(self.daily["A"], hourly_snow.sum(axis=1), rtol=0, atol=1e-12)
        np.testing.assert_array_equal(self.daily["S"], (hourly_snow > 0).any(axis=1))
        time = self.hourly["temperature_2m"].to_numpy().reshape(-1, 24)
        np.testing.assert_allclose(self.daily["Tmean"], time.mean(axis=1))

    def test_invalid_raw_timestamps_and_missing_values_fail_loudly(self):
        with self.grid_path.open() as handle:
            lines = [next(handle) for _ in range(9)]
        variants = {
            "duplicate": lines[:6] + [lines[5]] + lines[6:],
            "gap": lines[:5] + lines[6:],
            "missing": lines[:4] + [lines[4].replace(",-5.2,", ",,")] + lines[5:],
        }
        with tempfile.TemporaryDirectory() as folder:
            for name, variant in variants.items():
                with self.subTest(name=name):
                    path = Path(folder) / f"{name}.csv"
                    path.write_text("".join(variant))
                    with self.assertRaises(ValueError):
                        load_grid(path)

    def test_incomplete_day_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "24 hourly"):
            daily_aggregate(self.hourly.iloc[1:25])

    def test_earliest_and_latest_of_each_split(self):
        dates = [
            ("2005-01-04", "2020-12-31", 5841, 481),
            ("2021-01-01", "2023-12-31", 1095, 71),
            ("2024-01-01", "2026-10-31", 1035, 91),
        ]
        sets = split_dates(self.features)
        for frame, (start, stop, days, positives) in zip(sets.values(), dates):
            self.assertEqual(frame.index[0].date().isoformat(), start)
            self.assertEqual(frame.index[-1].date().isoformat(), stop)
            self.assertEqual(len(frame), days)
            self.assertEqual(frame["S"].sum(), positives)
        self.assertEqual(sum(map(len, sets.values())), len(self.features))

    def test_every_weather_feature_matches_earlier_rows(self):
        for offset, name in LAGGED.items():
            np.testing.assert_allclose(self.features[name], self.daily[offset].iloc[2:-1])
        for day in pd.to_datetime(["2005-01-04", "2021-01-01", "2024-01-01", "2026-10-31"], utc=True):
            past = self.daily.loc[day - pd.Timedelta(days=3):day - pd.Timedelta(days=1)]
            self.assertAlmostEqual(self.features.loc[day, "lag3_tmean"], past["Tmean"].mean())
            self.assertAlmostEqual(self.features.loc[day, "lag3_precip"], past["P"].sum())
            self.assertEqual(self.features.loc[day, "S"], self.daily.loc[day, "S"])

    def test_mutating_target_day_and_future_does_not_change_current_or_past_inputs(self):
        day = pd.Timestamp("2024-02-27", tz="UTC")
        changed = self.daily.copy()
        changed.loc[day:, "S"] = 1 - changed.loc[day:, "S"]
        for col in changed.columns.drop("S"):
            changed.loc[day:, col] = changed.loc[day:, col] + 100
        pd.testing.assert_frame_equal(
            self.features.loc[:day, FEATURES], make_features(changed).loc[:day, FEATURES]
        )


class ModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        files = discover_inputs(RAW, grid_only=True)
        hourly, _ = load_grid(files["grid"])
        cls.splits = split_dates(make_features(daily_aggregate(hourly)))
        cls.models, cls.base, cls.selected, cls.cutoffs, cls.candidates, cls.val = fit_and_select(
            cls.splits["train"], cls.splits["validation"],
            json.loads((ROOT / "results/metrics/selection.json").read_text())["backend"]
        )

    def test_scaler_fits_training_only_and_train_rates_are_used(self):
        train = self.splits["train"]
        scaler = self.models["logistic"].named_steps["scale"]
        self.assertEqual(scaler.n_samples_seen_, len(train))
        np.testing.assert_allclose(scaler.mean_, train[FEATURES].mean(), rtol=1e-13)
        self.assertEqual(self.base["frequency"], train["S"].mean())
        self.assertEqual(self.base["monthly"][1], train.loc[train.index.month == 1, "S"].mean())

    def test_selection_and_probabilities(self):
        for kind, selected in self.selected.items():
            self.assertEqual(selected["brier"], min(row["brier"] for row in self.candidates if row["model"] == kind))
        test = self.splits["test"]
        probs = predict(test, self.base, self.models)
        self.assertEqual(len(probs.columns), 6)
        self.assertTrue(np.isfinite(probs).all().all())
        self.assertTrue(((probs >= 0) & (probs <= 1)).all().all())
        self.assertEqual(list(probs.index), list(test.index))

    def test_saved_predictions_scores_and_model_round_trip(self):
        base = ROOT / "results"
        pred = pd.read_csv(base / "metrics" / "test_predictions.csv", index_col="date", float_precision="round_trip")
        selection = json.loads((base / "metrics" / "selection.json").read_text())
        cols = list(selection["names"])
        expected = pd.read_csv(base / "metrics" / "test_metrics.csv", index_col="model")
        actual = score_predictions(pred["S"], pred[cols], selection["cutoffs"])
        pd.testing.assert_frame_equal(actual, expected, check_dtype=False, rtol=1e-12, atol=1e-12)
        for key in cols:
            np.testing.assert_array_equal(pred[f"decision_{key}"], pred[key] >= selection["cutoffs"][key])
        test = self.splits["test"]
        for name in ("logistic", "forest"):
            with (base / "models" / f"{name}.pkl").open("rb") as handle:
                bundle = pickle.load(handle)
            scores = bundle["estimator"].predict_proba(test[bundle["features"]])[:, 1]
            np.testing.assert_allclose(scores, pred[name], rtol=1e-12, atol=1e-12)


class ProbabilityTests(unittest.TestCase):
    def test_ranking_metrics_cross_checked_by_hand(self):
        scores = probability_metrics([1, 0, 1, 0], [.7, .7, .5, .1])
        self.assertAlmostEqual(scores["roc_auc"], .625)
        self.assertAlmostEqual(scores["average_precision"], .5 * .5 + .5 * (2 / 3))
        one_class = probability_metrics([0, 0], [.2, .3])
        self.assertIsNone(one_class["roc_auc"])
        self.assertIsNone(one_class["average_precision"])

    def test_metrics_handle_undefined_precision(self):
        score = threshold_metrics([0, 1, 0, 1], [0, 0, 0, 0], .5)
        self.assertIsNone(score["precision"])
        self.assertEqual(score["recall"], 0.0)
        self.assertEqual(score["specificity"], 1.0)
        self.assertEqual(score["balanced_accuracy"], .5)
        self.assertEqual(score["f1"], 0.0)

    def test_simulation_known_cases_and_seed(self):
        draws, report = simulate([0, 1, 1, 0])
        self.assertTrue(np.all(draws == 2))
        self.assertEqual(report["analytical_variance"], 0)
        a, _ = simulate([.1, .2, .6])
        b, _ = simulate([.1, .2, .6])
        np.testing.assert_array_equal(a, b)
        self.assertLess(abs(a.mean() - .9), .02)
        with self.assertRaises(ValueError):
            simulate([.1, float("nan")])
        with self.assertRaises(ValueError):
            simulate([1.01])

    def test_saved_simulation_replays_exactly(self):
        metrics = ROOT / "results" / "metrics"
        summary = json.loads((metrics / "monte_carlo.json").read_text())
        pred = pd.read_csv(metrics / "test_predictions.csv", float_precision="round_trip")
        draws, replay = simulate(pred[summary["model"]], summary["seed"], summary["replicates"])
        saved = pd.read_csv(metrics / "monte_carlo_draws.csv")["simulated_snowfall_days"]
        np.testing.assert_array_equal(draws, saved)
        self.assertEqual((replay["lower"], replay["upper"]), (summary["lower"], summary["upper"]))
        self.assertEqual(summary["modeled_count"], pred["S"].sum())


if __name__ == "__main__":
    unittest.main()
