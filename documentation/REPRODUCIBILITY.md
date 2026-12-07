# Reproduction guide

The reference experiment uses the standalone NumPy backend identified in [selection.json](../results/metrics/selection.json). You can reproduce the prediction experiment from the checked-in grid CSV, or use the four exact archived inputs to reproduce the supplementary comparisons.

## Environment

The reference run used **Python 3.12.14**, NumPy 2.3.5, pandas 2.2.3, ReportLab 4.4.9, and pypdf 6.21.4. The commands below were verified on Linux. They use a POSIX shell and are written for Linux, macOS, or Windows via WSL with the equivalent dependencies installed. No manuscript source or separate typesetting system is required.

From the project root, create a virtual environment and install the pinned direct dependencies.

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1
```

## Core replay and tests

```bash
grid_replay=$(mktemp -d)
python run.py --backend numpy --output "$grid_replay"
python -m unittest discover -s tests -v
python verify_delivery.py --grid-only --replay "$grid_replay"
```

This mode rebuilds the daily table, statistical summaries from the grid, both model families and four baselines, predictions, scores, reliability, Monte Carlo draws, and 15 vector plots. It omits the supplementary comparison tables and station-temperature plot. The tests use the tracked grid snapshot and saved artifacts. The delivery check verifies the archived input hash and the 16 reference vector figures, then compares the core replay with the committed numerical outputs and fitted models. To check the input hash and figures without a replay, run `python verify_delivery.py`. Run `python run.py` to write a core replay to `replay/grid/`.

## Full replay with supplementary observations

For this optional step, obtain authorized local copies of the three supplementary CSVs in [data sources](DATA_PROVENANCE.md). Place them in the ignored directory `data/local/` alongside a copy of the bundled grid CSV. The [checksum manifest](ORIGINAL_CHECKSUMS.sha256) records the four archived data inputs. The check below uses the four recorded CSV hashes and runs from the repository root. To work from another authorized input directory, set `INPUTS_DIR` before running these commands.

```bash
inputs_dir=${INPUTS_DIR:-data/local}
python - "$inputs_dir" <<'PY'
import hashlib
import json
import sys
from pathlib import Path

inputs = Path(sys.argv[1])
audit = json.loads(Path("results/metrics/data_audit.json").read_text())
for source in audit["files"].values():
    path = inputs / source["name"]
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != source["sha256"]:
        raise SystemExit(f"Checksum mismatch for {path}")
    print(f"Verified {path.name}")
PY

full_replay=$(mktemp -d)
python run.py --inputs "$inputs_dir" --backend numpy --output "$full_replay"
python verify_delivery.py --replay "$full_replay"
```

Keep the archived filenames for the checksum check and exact replay. Input discovery tolerates filename suffixes such as `(1)` when matching files are byte-identical and rejects ambiguous inputs.

Replay outputs default to ignored directories so the reference outputs stay available for comparison. A full run with `--inputs` defaults to `replay/full/` if you omit `--output`. Supply `--grid-only` with `--inputs` if you're replaying the core experiment using a grid archive stored in a different directory.

| Output location within the replay | Contents |
| --- | --- |
| `data/processed/daily.csv` | Complete UTC daily grid and target before the three-day feature warm-up |
| `results/metrics/` | Input audit, validation and test probabilities and scores, selection record, curves, reliability, paired uncertainty, yearly/endpoint checks, and simulation |
| `results/tables/` | Descriptive statistics, conditional probabilities, splits, coefficient and permutation summaries, and full-run station/event comparisons |
| `results/models/` | Fitted `logistic.pkl` and `forest.pkl` bundles with estimator, feature order, and threshold |
| `results/figures/` | Vector PDFs. The three README PNGs are previews of existing vectors. |

Pickle files can execute code at load time. Use locally generated models or repository artifacts from a source you trust.

## Determinism and the optional backend

Seed **3301** controls forest sampling and feature permutations, **3302** controls the paired block bootstrap, and **3303** controls Monte Carlo. The verified run fixes the input bytes, direct dependency versions, and OpenBLAS thread count. Floating-point results can differ slightly across Python and BLAS builds. The verifier reports byte-identical artifacts separately from numerical matches (relative and absolute tolerance 1e-12). It checks schemas, labels, thresholds, counts, input hashes, and fitted-model predictions across all eligible dates. Environment differences are reported separately. For the original pinned runtime, add `--exact` to require byte equality and exact audit metadata. A different scikit-learn backend is a separate experiment, not a replay of this reference. [Validation record](FINAL_VALIDATION_REPORT.md)

The alternative backend uses a scikit-learn scaling and logistic pipeline and `RandomForestClassifier`. It shares the features, dates, and selection rules. The standalone NumPy and scikit-learn forests use different random sequences and tree-building details, so scores may differ. scikit-learn was unavailable in the reference environment and was outside the original reference workflow.

```bash
python -m pip install -r requirements-sklearn.txt
sklearn_replay=$(mktemp -d)
python run.py --grid-only --backend sklearn --output "$sklearn_replay"
```
