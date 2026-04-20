# Data integrity test suite

This test suite provides automated checks for the Global South sequential patent data pipeline. It verifies that the main outputs are internally consistent and constructed as intended, including filtering rules, aggregation results, quintile assignments, and network structure.

These checks focus on mechanical consistency rather than substantive validation. They are designed to detect issues such as incorrect totals, duplicated rows, invalid values, or inconsistencies across different data formats.

The tests are applied to pipeline outputs under `data/01_intermediate/` and analysis-ready tables under `data/02_analysis_ready/` (including patent-count panels, annual network centralities, and discretised sequence–network files). Some checks also keep legacy fallbacks for backward compatibility. When a test fails, the output indicates which condition was violated and in which file.

The test suite is integrated into a Continuous Integration (CI) workflow, ensuring that the same checks are automatically executed under a fixed software environment whenever the codebase is updated.

**Note:** Cities with the same name in different countries are treated as distinct entities (using `city` and `country_code` jointly), rather than being merged.

## Requirements

- Python 3.11
- `pandas`, `pytest` (and `numpy` for quintile tests)

Install with:

```bash
pip install pytest pandas numpy
```

## Running the tests

From the repository root:

```bash
pytest tests/ -v
```

Or with shorter tracebacks:

```bash
pytest tests/ -v --tb=short
```

Tests that require data files are skipped if the corresponding CSV is not available (e.g. when the data has not been generated yet or only part of the dataset is present). Once the data is available, all relevant tests will run.

## Test modules

| Module                                            | Purpose                                                                                                                          |
| ------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| `test_filtering.py`                               | Global South filtering: country codes, year range, non-empty identifiers, and country code/name consistency                      |
| `test_sequence.py`                                | City–year aggregation: validates proportional patent shares and separation of cities with the same name across countries         |
| `test_quintile_state.py`                          | Quintile state construction: zero → state 0; states in {1–5}; recomputed quintiles match stored states                           |
| `test_network.py`                                 | Network structure: no self-loops, no duplicate edges, positive weights, and degree/strength consistency                          |
| `test_cross_format.py`                            | Consistency between wide and panel formats: totals, row counts, key uniqueness, and complete entity–year grids                   |
| `test_centrality_cross_format.py`                 | Network centralities: consistency between wide trajectories and long panels; alignment with sequence–network data when available |
| `test_analysis_ready_patent_panels.py`            | Analysis-ready patent panels: consistency with wide data and across temporal aggregations (annual, 3y, 5y)                       |
| `test_analysis_ready_sequence_network_release.py` | Discretised sequence–network data: expected structure, year coverage, and categorical state values                               |
| `test_data_cleaning_utils.py`                     | Data cleaning utilities: city-name normalization, `n.a.` mapping, caching behavior, and traceability metadata                    |

## Data paths

Paths are defined in `tests/constants.py` relative to the repository root. The canonical dataset layout for this test suite is under `data/01_intermediate/` and `data/02_analysis_ready/` (the old `cleaned_data` tree is no longer the primary target for this README).

Preferred canonical locations include:

* `data/01_intermediate/01_filtering_and_cleaning/general/geoc_inv_person_global_south.csv`
* `data/01_intermediate/02_construction/sequence/general/general_numeric_data_patent_trajectories_by_city.csv`
* `data/02_analysis_ready/sequence/general/annual/general_global_quintiles_patent_sequence_data_by_city.csv`
* `data/02_analysis_ready/panel/patent_count/general/general_annual_panel_data.csv`
* `data/02_analysis_ready/network/general/annual/degree/city_network_edges.csv`

If none of the candidate paths exist for a given input, the corresponding tests are skipped. This allows the test suite to run on partial datasets without failing on missing optional files.

Optional datasets (used when available):

* `data/02_analysis_ready/panel/patent_count/`
* `data/02_analysis_ready/panel/centrality/`
* `data/02_analysis_ready/sequence_network/...`
* `data/02_analysis_ready/network/...`
* `data/01_intermediate/02_construction/sequence_network/...`


## Important Notes

### Data construction fix

The test suite assumes the corrected data construction logic that distinguishes cities with the same name in different countries.

Specifically:

* Aggregation is performed by `(city, country_code, year)` rather than `(city, year)`
* City identity is defined jointly by `city` and `country_code`

This ensures that cities such as "Camargo" in Brazil (BR) and Mexico (MX) are treated as distinct entries.

Before running the full test suite, make sure the data has been regenerated using the canonical pipeline entry points:

* `01_general_global_south/00_data_cleaning/02_overall_patents_trajectories_by_city.ipynb`
* `02_specific_domain_sequence_data/01_sequence_data/computing/01_annual_patent_trajectories_by_city.ipynb`
* `02_specific_domain_sequence_data/01_sequence_data/environmental_technology/01_annual_patent_trajectories_by_city.ipynb`
* `02_specific_domain_sequence_data/01_sequence_data/medicine/01_annual_patent_trajectories_by_city.ipynb`
* `03_network_related/01_degree_centrality/03_panel/01_build_network_panel_data.ipynb`
* `03_network_related/02_betweenness_centrality/03_panel/01_build_network_panel_data.ipynb`
* `03_network_related/03_page_rank_centrality/03_panel/01_build_network_panel_data.ipynb`
