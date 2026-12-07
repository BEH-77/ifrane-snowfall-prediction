"""Verify the archived inputs and reference analysis against an independent replay."""
import argparse
import hashlib
import json
import math
import pickle
from pathlib import Path

import numpy as np
import pandas as pd
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent
AUDIT = Path("results/metrics/data_audit.json")
SUPPLEMENTARY_TABLES = {
    Path("results/tables") / f"{table}.csv"
    for table in ("dgm_city_snow", "station_agreement", "station_hourly_pairs")
}
RTOL = ATOL = 1e-12


def require(condition, message):
    if not condition:
        raise ValueError(message)


def compare_json(expected, actual, path):
    """Allow floating-point roundoff, not changes in structure or integer counts."""
    if isinstance(expected, dict):
        require(isinstance(actual, dict) and expected.keys() == actual.keys(), f"Keys differ: {path}")
        for key in expected:
            compare_json(expected[key], actual[key], f"{path}.{key}")
    elif isinstance(expected, list):
        require(isinstance(actual, list) and len(expected) == len(actual), f"List differs: {path}")
        for i, (left, right) in enumerate(zip(expected, actual)):
            compare_json(left, right, f"{path}[{i}]")
    elif isinstance(expected, float):
        require(type(actual) in (int, float) and math.isclose(expected, actual, rel_tol=RTOL, abs_tol=ATOL),
                f"Number differs: {path}")
    else:
        require(type(expected) is type(actual) and expected == actual, f"Value differs: {path}")


def compare_models(expected, actual, analysis):
    # Only load trusted reference artifacts and locally generated replays.
    from src.features import make_features
    daily = pd.read_csv(analysis / "data/processed/daily.csv", index_col="date", parse_dates=True)
    features = make_features(daily)
    with expected.open("rb") as stream:
        left = pickle.load(stream)
    with actual.open("rb") as stream:
        right = pickle.load(stream)
    require(left.keys() == right.keys(), "Model bundle keys differ")
    require(left["features"] == right["features"] and left["threshold"] == right["threshold"],
            "Model bundle features or threshold differ")
    require(type(left["estimator"]) is type(right["estimator"]), "Estimator types differ")
    rows = features[left["features"]]
    lprob = left["estimator"].predict_proba(rows)
    rprob = right["estimator"].predict_proba(rows)
    np.testing.assert_allclose(lprob, rprob, rtol=RTOL, atol=ATOL)
    np.testing.assert_array_equal(lprob[:, 1] >= left["threshold"], rprob[:, 1] >= right["threshold"])


def compare_replay(analysis, replay, *, grid_only=False, exact=False):
    saved = list((analysis / "data/processed").rglob("*.csv"))
    for pattern in ("*.csv", "*.json", "*.pkl"):
        saved.extend((analysis / "results").rglob(pattern))
    paths = {path.relative_to(analysis) for path in saved} - {AUDIT}
    require(bool(paths), "No reference artifacts found")
    if grid_only:
        paths -= SUPPLEMENTARY_TABLES

    expected = json.loads((analysis / AUDIT).read_text())
    if grid_only:
        expected.pop("supplementary", None)
        expected["files"] = {"grid": expected["files"]["grid"]}
    actual = json.loads((replay / AUDIT).read_text())
    if exact:
        require(expected == actual, "Replay audit differs (including environment)")
    else:
        expected_versions = expected.pop("versions")
        actual_versions = actual.pop("versions")
        if expected_versions != actual_versions:
            print(f"Runtime differs: reference={expected_versions}; replay={actual_versions}")
        compare_json(expected, actual, str(AUDIT))

    identical, numerical = [], []
    for relative in sorted(paths):
        left, right = analysis / relative, replay / relative
        if left.read_bytes() == right.read_bytes():
            identical.append(relative)
            continue
        require(not exact, f"Replay bytes differ: {relative}")
        if relative.suffix == ".csv":
            pd.testing.assert_frame_equal(
                pd.read_csv(left, float_precision="round_trip"),
                pd.read_csv(right, float_precision="round_trip"),
                check_exact=False, rtol=RTOL, atol=ATOL)
        elif relative.suffix == ".json":
            compare_json(json.loads(left.read_text()), json.loads(right.read_text()), str(relative))
        else:
            compare_models(left, right, analysis)
        numerical.append(relative)
    print(f"Replay: {len(identical)} byte-identical and {len(numerical)} numerically equivalent artifacts; audit matched.")
    for path in numerical:
        print(f"  Numerical comparison: {path}")


def check_reference(analysis):
    audit = json.loads((analysis / AUDIT).read_text())
    grid = audit["files"]["grid"]
    raw = analysis / "data/raw" / grid["name"]
    with raw.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    require(digest == grid["sha256"], "Archived grid checksum differs")
    figures = sorted((analysis / "results/figures").glob("*.pdf"))
    require(len(figures) == 16, f"Expected 16 reference figures, found {len(figures)}")
    for figure in figures:
        require(len(PdfReader(figure, strict=True).pages) == 1, f"Invalid figure: {figure}")
    print(f"Archived grid checksum and {len(figures)} reference vector PDFs checked.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--analysis", type=Path, default=ROOT)
    parser.add_argument("--replay", type=Path, help="Compare results against an independent trusted run")
    parser.add_argument("--grid-only", action="store_true", help="Exclude supplementary outputs from replay comparison")
    parser.add_argument("--exact", action="store_true", help="Require identical artifact bytes and audit metadata")
    args = parser.parse_args()
    if (args.grid_only or args.exact) and args.replay is None:
        parser.error("--grid-only and --exact require --replay")
    check_reference(args.analysis)
    if args.replay:
        compare_replay(args.analysis, args.replay, grid_only=args.grid_only, exact=args.exact)
