# Data folder guide (beginner-friendly)

If you are new here: **use `02_analysis_ready` for analysis.** The other top-level folders are mostly pipeline steps you only need when reproducing the full workflow.

## What each top-level folder is for

```text
data/
├── 00_data_sources/      # Raw upstream files (downloads, vendor extracts). Do not treat as our final database.
├── 01_intermediate/      # Cleaning, construction, large in-between tables (for reproduction only).
├── 02_analysis_ready/    # Finished tables for reuse and future applications (start here).
├── 03_documentation/     # Catalog, column notes, path migration, small tables for quality checks.
└── 04_demonstration/     # Example figures and similar showcase files. 
```

The numbers are just pipeline order: 00 → 01 → 02, which help you see what is early vs late in the build.

## Four analysis formats

All of these live under `data/02_analysis_ready/`:

1. **`sequence`** — City trajectories as ordered categories (for example quintiles or a no-patent state). Use this for sequence analysis.
2. **`network`** — Collaboration networks as node and edge tables, often split by year or rolling window. Use this for network analysis. 
3. **`sequence_network`** — Network measures (such as centrality) stored in the same trajectory style as sequence data. It is also used in sequence analysis. 
4. **`panel`** — Long tables: one row per city (and country, time window), ready for panel regression models.

### Where to look on disk

- Sequence:  
  `data/02_analysis_ready/sequence/general/{annual,y3,y5}/`  
  `data/02_analysis_ready/sequence/domain/{computing,environmental_technology,medicine}/{annual,y3,y5}/`
- Network: `data/02_analysis_ready/network/...` (same `general` / `domain` and `annual`, `y3`, `y5` idea)
- Sequence–network: `data/02_analysis_ready/sequence_network/...`
- Panel:  
  - Patent counts: `data/02_analysis_ready/panel/patent_count/general/` and `.../domain/...`  
  - Centrality: `data/02_analysis_ready/panel/centrality/{degree,betweenness,pagerank}/general/` and `.../domain/...`

### Naming you will see in paths

- **Time window:** `annual` (year-by-year), `y3` (three-year blocks), `y5` (five-year blocks).
- **Domain:** `general` (all domains together in one build) or `computing`, `environmental_technology`, `medicine`.

## How to find one specific file

1. Skim `data/03_documentation/README.md` so you know what each index file does.  
2. Open `data/03_documentation/dataset_catalog.csv` and search by keyword; the `path` column is the path from the repository root.  
3. If an old blog or script mentions `data/cleaned_data` or similar, read `data/03_documentation/PATH_MIGRATION_GUIDE.md`.  
4. For shared column meanings, see `data/03_documentation/data_dictionary.md`.

## Notes for people reproducing the pipeline

- **`01_intermediate`** can be large and its layout may change when steps are refactored. Casual readers can skip it.  
- **`00_data_sources`** may not all be in git; you may need to obtain some files separately (see project-level instructions).  
- Small quality-check outputs sit in `data/03_documentation/quality_checks/general/`; short filenames are described in `data/03_documentation/README.md`.
