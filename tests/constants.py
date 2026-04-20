"""
@Author  : Yuqi Liang 梁彧祺, Jan Meyerhoff-Liang
@File    : constants.py
@Time    : 10/02/2026 12:43
@Desc    :

Shared constants and path definitions for data integrity tests.

This module defines common file paths, dataset locations, and configuration
parameters used across test modules. Paths are resolved relative to the
repository root, with fallback logic to support different data layouts
(e.g. cleaned_data, intermediate, or analysis_ready exports).

It also includes reference constants such as the study year range,
entity column definitions, and the set of Global South country codes.
"""

from pathlib import Path

# Repository root (parent of tests/)
REPO_ROOT = Path(__file__).resolve().parent.parent


def _first_existing_path(*candidates: Path) -> Path:
    """
    Return the first path that exists on disk.

    Tests use ``path.exists()`` before loading; if none exist, the first candidate
    is returned so skip messages still point at the preferred (canonical) location.
    """
    for p in candidates:
        if p.exists():
            return p
    return candidates[0]


# ---------------------------------------------------------------------------
# Data paths (relative to REPO_ROOT)
# ---------------------------------------------------------------------------
DATA_DIR = REPO_ROOT / "data"
CLEANED_DIR = DATA_DIR / "cleaned_data"
GENERAL_DATA_DIR = CLEANED_DIR / "general_data"
PURE_PANEL_DIR = CLEANED_DIR / "pure_panel_data" / "general"
NETWORK_DIR = DATA_DIR / "network_data"

# Analysis-ready and intermediate trees (see data/README.md and dataset_catalog.csv)
ANALYSIS_READY_DIR = DATA_DIR / "02_analysis_ready"
RELEASE_PANEL_PATENT_DIR = ANALYSIS_READY_DIR / "panel" / "patent_count"
INTERMEDIATE_FILTERING_GENERAL_DIR = (
    DATA_DIR / "01_intermediate" / "01_filtering_and_cleaning" / "general"
)
INTERMEDIATE_SEQUENCE_GENERAL_DIR = DATA_DIR / "01_intermediate" / "02_construction" / "sequence" / "general"
ANALYSIS_READY_SEQUENCE_GENERAL_ANNUAL_DIR = ANALYSIS_READY_DIR / "sequence" / "general" / "annual"
ANALYSIS_READY_NETWORK_EDGES_FALLBACK = (
    ANALYSIS_READY_DIR / "network" / "general" / "annual" / "degree" / "city_network_edges.csv"
)

# Filtered inventor-level data (only rows where inventor's country is Global South).
# Prefer Zenodo-style ``cleaned_data``; fall back to notebook output under ``01_intermediate``.
INVENTOR_GS_CSV = _first_existing_path(
    GENERAL_DATA_DIR / "geoc_inv_person_global_south.csv",
    INTERMEDIATE_FILTERING_GENERAL_DIR / "geoc_inv_person_global_south.csv",
)

# Wide-format sequence: one row per city, columns [entity_cols, 1980, ..., 2014] (patent counts)
WIDE_SEQUENCE_CSV = _first_existing_path(
    GENERAL_DATA_DIR / "general_numeric_data_patent_trajectories_by_city.csv",
    INTERMEDIATE_FILTERING_GENERAL_DIR / "general_numeric_data_patent_trajectories_by_city.csv",
    INTERMEDIATE_SEQUENCE_GENERAL_DIR / "general_numeric_data_patent_trajectories_by_city.csv",
)

# Quintile state sequence: same shape as wide, values 0 or 1-5 (or NaN for no patents)
QUINTILE_SEQUENCE_CSV = _first_existing_path(
    GENERAL_DATA_DIR / "general_global_quintiles_patent_sequence_data_by_city.csv",
    INTERMEDIATE_FILTERING_GENERAL_DIR / "general_global_quintiles_patent_sequence_data_by_city.csv",
    ANALYSIS_READY_SEQUENCE_GENERAL_ANNUAL_DIR
    / "general_global_quintiles_patent_sequence_data_by_city.csv",
)

# Panel (long) format: one row per (city, year) or (city, period)
PANEL_ANNUAL_CSV = _first_existing_path(
    PURE_PANEL_DIR / "general_annual_panel_data.csv",
    RELEASE_PANEL_PATENT_DIR / "general" / "general_annual_panel_data.csv",
)
PANEL_3Y_CSV = _first_existing_path(
    PURE_PANEL_DIR / "general_3y_panel_data.csv",
    RELEASE_PANEL_PATENT_DIR / "general" / "general_3y_panel_data.csv",
)
PANEL_5Y_CSV = _first_existing_path(
    PURE_PANEL_DIR / "general_5y_panel_data.csv",
    RELEASE_PANEL_PATENT_DIR / "general" / "general_5y_panel_data.csv",
)

# City network edges (cross-city collaboration). Legacy single file under network_data/,
# or the same logical table shipped next to annual network metrics in 02_analysis_ready.
CITY_NETWORK_EDGES_CSV = _first_existing_path(
    NETWORK_DIR / "city_network_edges.csv",
    ANALYSIS_READY_NETWORK_EDGES_FALLBACK,
)
# Numeric centrality trajectories before discretized sequence–network CSVs (reproduction / QA; may be absent)
INTERMEDIATE_SEQNET_DIR = DATA_DIR / "01_intermediate" / "02_construction" / "sequence_network"
INTERMEDIATE_SEQNET_GENERAL_DIR = INTERMEDIATE_SEQNET_DIR / "general"

# Year range used in the pipeline
START_YEAR = 1980
END_YEAR = 2014

# Entity columns (no year dimension) in wide-format data
ENTITY_COLS = ["city", "country_code", "country_name", "continent"]

# Wide-format city trajectories that include city_id (network / sequence–network style)
ENTITY_COLS_WITH_CITY_ID = ["city_id", "city", "country_code", "country_name", "continent"]

# ---------------------------------------------------------------------------
# Global South country codes (ISO 3166-1 alpha-2)
# Same set as in 01_select_those_in_global_south.ipynb (146 codes).
# Note: Only includes countries explicitly listed in BISA Global South list.
# Gulf countries: BH, OM, SA (Kuwait, Qatar, UAE are NOT included as they are not in BISA list).
# ---------------------------------------------------------------------------
GLOBAL_SOUTH_COUNTRY_CODES = frozenset({
    "AF", "AG", "AL", "AM", "AO", "AR", "AZ", "BA", "BB", "BD", "BF", "BH", "BI", "BJ",
    "BN", "BO", "BR", "BS", "BT", "BW", "BZ", "CD", "CF", "CG", "CI", "CL", "CM", "CN", "CO",
    "CR", "CU", "CV", "DJ", "DM", "DO", "DZ", "EC", "EG", "ER", "ET", "FJ", "FM", "GA", "GD",
    "GE", "GH", "GM", "GN", "GQ", "GT", "GW", "GY", "HN", "HT", "ID", "IN", "IQ", "IR", "JM",
    "JO", "KE", "KG", "KH", "KI", "KM", "KN", "KP", "KZ", "LA", "LB", "LC", "LK", "LR",
    "LS", "LY", "MA", "ME", "MG", "MH", "MK", "ML", "MM", "MN", "MR", "MU", "MV", "MW", "MX",
    "MY", "MZ", "NA", "NE", "NG", "NI", "NP", "NR", "OM", "PA", "PE", "PG", "PH", "PK", "PR",
    "PS", "PW", "PY", "RS", "RW", "SA", "SB", "SC", "SD", "SL", "SN", "SO", "SR", "SS",
    "ST", "SV", "SY", "SZ", "TD", "TG", "TH", "TJ", "TL", "TM", "TN", "TO", "TR", "TT", "TV",
    "TZ", "UG", "UY", "UZ", "VC", "VE", "VN", "VU", "WS", "XK", "YE", "ZA", "ZM", "ZW",
})
