"""
@Author  : Jan Meyerhoff-Liang
@File    : network_paths.py
@Time    : 09/02/2026 16:21
@Desc    : Canonical filesystem paths for network construction outputs and raw CPC/tech sources.

Central path constants for network construction under data/01_intermediate/02_construction/network/.

Every script should import paths from here so outputs stay consistent.
Refreshed by: 03_network_related/00_network_prep/run_network_prep.py
"""

from __future__ import annotations

from pathlib import Path

from .network_country_utils import find_project_root

_NETWORK_UTILS_DIR = Path(__file__).resolve().parent


def repo_root() -> Path:
    """Repository root (directory that contains data/ and 03_network_related/)."""
    return find_project_root(_NETWORK_UTILS_DIR)


# Patents with ≥1 Global South inventor, all co-inventor rows; input to domain split & centrality.
ALL_INVENTORS_NETWORK_CSV: Path = (
    repo_root()
    / "data"
    / "01_intermediate"
    / "02_construction"
    / "network"
    / "general"
    / "geoc_inv_person_global_south_patents_all_inventors.csv"
)

# One subdirectory per domain name (computing, environmental_technology, medicine).
DOMAIN_NETWORK_OUTPUT_DIR: Path = (
    repo_root() / "data" / "01_intermediate" / "02_construction" / "network" / "domain"
)

# 5-year city collaboration maps from 00_network_prep step 4 (metric-agnostic; not analysis-ready).
# Under data/04_demonstration/networks/ alongside centrality demo notebooks.
# Layout: .../prep_city_network_by_domain/{domain}/{domain}_network_{period}.png
PREP_CITY_NETWORK_MAPS_DIR: Path = (
    repo_root()
    / "data"
    / "04_demonstration"
    / "networks"
    / "prep_city_network_by_domain"
)

# Optional demo script (same folder as PNG outputs); run after step 4 CSVs exist.
PREP_CITY_NETWORK_MAPS_SCRIPT: Path = PREP_CITY_NETWORK_MAPS_DIR / "visualize_prep_city_network_maps.py"

CPC_ALL_TXT: Path = repo_root() / "data" / "00_data_sources" / "cpc_all.txt"
TECH_ALL_TXT: Path = repo_root() / "data" / "00_data_sources" / "tech_all.txt"
