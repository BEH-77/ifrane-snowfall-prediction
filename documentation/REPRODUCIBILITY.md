# Reproduction guide

The [paper](../paper/FINAL_PAPER.pdf) uses the standalone NumPy backend identified in [selection.json](../results/metrics/selection.json). You can reproduce the prediction experiment from the checked-in grid CSV, or use the four exact archived inputs to reproduce the supplementary comparisons and regenerate the paper.

## Environment

The reference run used **Python 3.12.14**, NumPy 2.3.5, pandas 2.2.3, ReportLab 4.4.9, and pypdf 6.21.4. The commands below were verified on Linux. They use a POSIX shell and are written for Linux, macOS, or Windows via WSL with the equivalent dependencies installed. For PDF verification install Poppler's `pdftotext` and `pdftoppm`. Paper generation also needs Liberation Serif Regular, Bold, Italic, and BoldItalic TTFs. The default font directory is `/usr/share/fonts/liberation`. Pass `--font-dir /path/to/liberation-ttfs` if your installation uses another directory.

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
python run.py --grid-only --inputs data/raw --backend numpy --output "$grid_replay"
python -m unittest discover -s tests -v
python verify_delivery.py --grid-only --replay "$grid_replay"
```

This mode rebuilds the daily table, statistical summaries from the grid, both model families and four baselines, predictions, scores, reliability, Monte Carlo draws, and 15 vector plots. It omits the supplementary comparison tables and station-temperature plot. The tests use the tracked grid snapshot and saved artifacts. The delivery check verifies the published PDF and compares the core replay with the committed numerical outputs and fitted models. It also checks the grid audit, including the input digest. To validate the release PDF without a replay, run `python verify_delivery.py`.

## Full replay and paper generation

Use the same archived files listed in [data sources](DATA_PROVENANCE.md). The original project layout has all four CSVs one directory above the repository. With that layout, check the entire original archive and run the analysis as follows.

```bash
(cd .. && sha256sum --check snowfall_project_final/documentation/ORIGINAL_CHECKSUMS.sha256)

full_replay=$(mktemp -d)
python run.py --inputs .. --backend numpy --output "$full_replay"
python build_paper.py --analysis "$full_replay" --pdf "$full_replay/FINAL_PAPER.pdf"
python verify_delivery.py --replay "$full_replay"
python verify_delivery.py --analysis "$full_replay" --pdf "$full_replay/FINAL_PAPER.pdf"
cmp paper/FINAL_PAPER.pdf "$full_replay/FINAL_PAPER.pdf"
```

If the repository directory has a different name, adjust the checksum manifest path. On macOS use `shasum -a 256 -c` in place of GNU `sha256sum --check`. If working with only the four CSVs, compare their digests individually to the [input hashes](../results/metrics/data_audit.json) and use `--inputs data/local` or another directory containing all four. Include a copy of the bundled grid CSV when using a different input directory. Discovery tolerates filename suffixes such as `(1)` when matching files are byte-identical and rejects ambiguous inputs. Exact replay uses the recorded original filenames for the audit.

Keep replay outputs separate from the checked-in artifacts. The short `python run.py` command follows the original full workflow, reads the parent directory, and writes into this project. A grid-only replay defaults to `replay/grid/` if you omit `--output`.

The [editable manuscript](../paper/editable_source/manuscript.md) uses numbered figure, table, and equation directives and named placeholders. [Paper content code](../paper/editable_source/paper_content.py) builds the tables and numerical text from the saved analysis. The builder regenerates vector drawings from the analysis data, including the hourly pairs used for Figure 5. A fresh paper build therefore needs a full replay or a complete local analysis directory. The release PDF and its published figures can be read and checked directly after cloning.

| Output location within the replay | Contents |
| --- | --- |
| `data/processed/daily.csv` | Complete UTC daily grid and target before the three-day feature warm-up |
| `results/metrics/` | Input audit, validation and test probabilities and scores, selection record, curves, reliability, paired uncertainty, yearly/endpoint checks, and simulation |
| `results/tables/` | Descriptive statistics, conditional probabilities, splits, coefficient and permutation summaries, and full-run station/event comparisons |
| `results/models/` | Fitted `logistic.pkl` and `forest.pkl` bundles with estimator, feature order, and threshold |
| `results/figures/` | Vector PDFs. The three README PNGs are previews of existing vectors. |
| `FINAL_PAPER.pdf` | Rebuilt paper when using the full replay command above |

Pickle files can execute code at load time. Use locally generated models or repository artifacts from a source you trust.

## Determinism and the optional backend

Seed **3301** controls forest sampling and feature permutations, **3302** controls the paired block bootstrap, and **3303** controls Monte Carlo. The verified run fixes the input bytes, direct dependency versions, and OpenBLAS thread count. Exact file comparisons can also depend on the Python patch release, BLAS/platform, library versions, source basenames, and the fonts used to build the PDF. The original and rebuilt PDF SHA-256 was `c19aebade1ccc6ea2bfd01ac71345cbf84e866b5a41a0a4607f354fc764123ef`. [Validation record](FINAL_VALIDATION_REPORT.md)

The alternative backend uses a scikit-learn scaling and logistic pipeline and `RandomForestClassifier`. It shares the features, dates, and selection rules. The standalone NumPy and scikit-learn forests use different random sequences and tree-building details, so scores may differ. scikit-learn was unavailable in the reference environment and was outside the verified paper workflow.

```bash
python -m pip install -r requirements-sklearn.txt
sklearn_replay=$(mktemp -d)
python run.py --grid-only --backend sklearn --output "$sklearn_replay"
```
