# Open-Source Code Repository for the Paper "A City-Level Patent Data Infrastructure for Innovation Trajectories and Networks across Seven Global South Countries"

This repository holds cleaned, analysis-ready sequential patent datasets for Global South cities, together with Python scripts and jupyter notebooks used to build them. 

**Want to use the final database directly?** Go to **`data/02_analysis_ready/`** — that is the analysis-ready export (sequence, network, sequence–network, and panel tables). 

For a short tour of those subfolders, see [`data/README.md`](data/README.md). To look up a file by name or topic, use [`data/03_documentation/dataset_catalog.csv`](data/03_documentation/dataset_catalog.csv).

**Want to see or rerun the code to see how it was built?** Browse the numbered code folders at the repo root: 
* **`01_general_global_south/`** (cleaning and general Global South builds),
* **`02_specific_domain_sequence_data/`** (domain-specific sequence and panel steps), and 
* **`03_network_related/`** (network construction, centralities, and network-side panels). 

Intermediate tables from those steps live under **`data/01_intermediate/`** (everything that fits GitHub is here; the largest tables are linked below on Zenodo).

**New to sequence analysis?** Start with the examples under [`data/04_demonstration/`](data/04_demonstration/) (see [`data/04_demonstration/README.md`](data/04_demonstration/README.md) for what is in each subfolder). For concepts and step-by-step code tutorials, use the **Sequenzo** documentation; Sequenzo is a fast, scalable Python package for social sequence analysis: [sequenzo.yuqi-liang.tech](https://sequenzo.yuqi-liang.tech/).

## Repository layout

Top level (numbers are just an ordering that matches the pipeline):

```text
.
├── 01_general_global_south/          # Notebooks and Python: raw → Global South subset → general trajectories / panel prep
├── 02_specific_domain_sequence_data/ # Domain slices (computing, environmental technology, medicine): sequence and panel code
├── 03_network_related/               # Collaboration networks, centrality metrics, network trajectories and panels
├── data/
│   ├── 00_data_sources/              # Raw upstream text files you download separately (see Harvard Dataverse below)
│   ├── 01_intermediate/              # In-between CSVs and pipeline outputs (large files partly on Zenodo; see below)
│   ├── 02_analysis_ready/            # Finished tables for reuse (start here if you only need data)
│   ├── 03_documentation/             # Catalog, data dictionary, path migration notes, small quality-check tables
│   └── 04_demonstration/             # Example figures and similar showcase files
├── scripts/                          # Utility scripts (keep for reproducing/maintaining the pipeline; optional if you only use final CSVs)
├── tests/                            # Automated checks
└── documentation/                    # Extra notes (e.g. git and large-file policy)
```

## Files that are too large for GitHub to store

Note that the following information does not affect those that wish to download the final database. In this section, we would like to explain to those that are curious why we do not store all the data sources and parts of the intermediate data. 

GitHub blocks very large files (on the order of 100 MB per file). This repo therefore **does not** store the full raw data and the biggest intermediate CSVs in git.

### Raw upstream files (`data/00_data_sources/`)

Place raw inputs under:

`data/00_data_sources/`

Obtain them from the Harvard Dataverse dataset **[Geocoding of worldwide patent data](https://doi.org/10.7910/DVN/OTTBDX)** (DOI `10.7910/DVN/OTTBDX`). You will need these three files (use these exact names under `data/00_data_sources/`):

- `data/00_data_sources/cpc_all.txt`
- `data/00_data_sources/geoc_inv_person.txt`
- `data/00_data_sources/tech_all.txt`

After you download them, keep them in `data/00_data_sources/` so local notebooks and scripts can find them.

The underlying geocoded patent data originate from [de Rassenfosse et al. (2019)](https://doi.org/10.1038/s41597-019-0264-6), *Geocoding of worldwide patent data*, Scientific Data, 6, 260. We thank the authors for making this dataset publicly available.

### Large intermediate tables (`data/01_intermediate/`)

The heaviest tables produced while cleaning and constructing networks are documented and archived separately because they exceed normal git and GitHub limits.

For those large intermediate datasets, please see our data records on Zenodo **[https://doi.org/10.5281/zenodo.1965166](https://doi.org/10.5281/zenodo.1965166)**.

Smaller scripts and outputs that **do** fit the size limit may still appear under `data/01_intermediate/` in this repository.

## Only If You Plan to Upload Changes Using Your Own GitHub

If you only read or use the data, you can skip this part.  
If you plan to commit code/data changes from your local clone, please read **[`documentation/git.md`](documentation/git.md)** first. It explains how this repo prevents accidentally committing very large files.

## Team

**Jan H. E. Meyerhoff-Liang**  
Institute for New Economic Thinking, University of Oxford, Oxford, United Kingdom  
Blavatnik School of Government, University of Oxford, Oxford, United Kingdom  

**Yuqi Liang**  
Department of Sociology, University of Oxford, Oxford, United Kingdom  
Institute for New Economic Thinking, University of Oxford, Oxford, United Kingdom  
St Catherine's College, University of Oxford, Oxford, United Kingdom  
