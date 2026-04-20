# Documentation folder for data (`03_documentation`)

This folder holds indexes and explanations, not the main analysis tables. For tables you load Python or R, please start under `data/02_analysis_ready/` (see `data/README.md`).

## Files in this folder (root of `03_documentation`)

| File | What it is |
|------|------------|
| `README.md` | This guide. |
| `dataset_catalog.csv` | Master list of datasets: one row per file; the `path` column is the path from the repo root. |
| `data_dictionary.md` | Short glossary of columns that appear in many tables (for example `city_id`, `state`). |
| `data-roadmap.pdf` | One-page picture of stages and outputs (also referenced from the paper). |
| `PATH_MIGRATION_GUIDE.md` | Maps old folder names (`data_sources`, `cleaned_data`, …) to the current layout. |

## `quality_checks/general/` (small CSV summaries)

These files are audit tables from the cleaning pipeline, not full patent extracts.

| File | What it contains (in plain words) |
|------|-----------------------------------|
| `coverage_overall.csv` | Whole-sample coverage: any CPC annotation, three-domain union under domain classification (CPC-only vs CPC+IPC), and related counts. |
| `coverage_by_country.csv` | Same style of metrics as above, split by country. |
| `coverage_manuscript.csv` | Country table with general classification available, three-domain union, and per-domain shares—handy for text and tables in the paper. |
| `coverage_domain_sources.csv` | Summary comparing domain tagging when you rely on CPC only vs CPC + IPC. |

They are written by notebooks or scripts in the cleaning steps. If you change definitions, re-run those steps so the CSVs stay in sync.
