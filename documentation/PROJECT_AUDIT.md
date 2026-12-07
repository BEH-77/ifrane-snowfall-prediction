# Inventory and critical audit

Reviewed all 14 supplied files before creating the final project directory. The hidden workspace control directories held no project files.

| Original input | What it contains and how it was used |
|---|---|
| Updated Layout PDF | Eleven-page A4, two-column primary manuscript, with nine original figures and substantial descriptive, probability, and station-comparison sections. Both machine-learning headings were empty. The abstract, workflow, discussion, and conclusion ended at the statistical foundation. |
| 01 Statistical Analysis MTH 3301.ipynb | Two cells: a documented research plan and a long executed analysis cell. The latter includes printed results and displayed figures. Used as the reference for aggregation, exploratory statistics, and station matching. Hardcoded filenames and working-directory outputs were replaced in the separate rerunnable implementation. |
| 01 Statistical Analysis MTH 3301.pdf and More Organized PDF | Two renderings of the statistical notebook, 61 and 64 pages. Cross-checked the formulas, printed results, and plot subjects against the notebook and manuscript. |
| Open-Meteo hourly CSV | Primary input, with a metadata preamble and unit-bearing field names. Date-tagged GMT aggregation is the notebook convention. |
| Ifrane 60160 monthly and hourly CSVs | JMA monthly temperature/precipitation and Infoclimat hourly temperature/RH comparisons. Kept as separately matched pairs. |
| DGM-attributed events CSV | Published, sparse, mixed-location and mixed-variable event list. Kept as an event-date comparison. |
| Six WhatsApp images | Existing notes and graphics on dataset roles, units, initial counts, monthly frequencies, and evaluating the rare positive class. |
| Editable source, syllabus, and standalone literature | None was present. The references in the existing manuscript served as the bibliography to verify against publisher or author-institution sources. |

Malak's existing workflow is the source of the descriptive tables, Bernoulli and Bayes calculations, empirical temperature distribution, seasonality, conditional rates, covariance and correlation, lagged persistence, label sensitivity, and supplementary comparisons. This distinction between historical association and next-day testing is preserved. The separate implementation re-executes those results and adds Badreddine's chronological models, evaluation, simulation and technical integration.

The archived CSV metadata names coordinates, elevation, offset and timezone, but supplies no request URL or model identifier. The manuscript's presumed Best Match setting is retained as an inference. The API's accumulation fields refer to the preceding hour. The historical aggregation preserves the GMT **timestamp date**, so the physical interval ending at midnight is assigned to the date of its timestamp. No target-date row enters its own predictors. Delivery latency and the revision status of the archived estimates are unknown.

Integrity of each original file was checked by comparing its SHA-256 digest before and after the work. Raw input snapshots were never overwritten.

## Publication inventory

The public source tree includes the unchanged primary Open-Meteo archive under its data attribution terms, the daily dataset, the original numerical and model outputs used in the paper, the vector results, and the final PDF with its editable source. Three PNG previews for the README come directly from the existing vector plots.

The original notebook, draft PDFs, screenshots, and supplementary raw CSVs stay in the local archive. The paired hourly station table also stays local. The repository includes the published aggregate station scores and the five cited city-event comparisons. The separate [data guide](DATA_PROVENANCE.md) records the access and attribution for each source. The [reproduction guide](REPRODUCIBILITY.md) distinguishes what runs from a fresh clone and what requires the original archive.
