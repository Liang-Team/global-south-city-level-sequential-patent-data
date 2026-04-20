from __future__ import annotations

from pathlib import Path
import csv


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_ROOT = PROJECT_ROOT / "data"

DATA_SOURCES_ROOT = DATA_ROOT / "00_data_sources"
INTERMEDIATE_ROOT = DATA_ROOT / "01_intermediate"
ANALYSIS_READY_ROOT = DATA_ROOT / "02_analysis_ready"
DATA_DOC_ROOT = DATA_ROOT / "03_documentation"
QUALITY_CHECKS_ROOT = DATA_DOC_ROOT / "quality_checks"

FILTERING_AND_CLEANING_ROOT = INTERMEDIATE_ROOT / "01_filtering_and_cleaning"
CONSTRUCTION_ROOT = INTERMEDIATE_ROOT / "02_construction"

SEQUENCE_ROOT = ANALYSIS_READY_ROOT / "sequence"
NETWORK_ROOT = ANALYSIS_READY_ROOT / "network"
SEQUENCE_NETWORK_ROOT = ANALYSIS_READY_ROOT / "sequence_network"
PANEL_ROOT = ANALYSIS_READY_ROOT / "panel"

WINDOW_TOKENS = {"annual", "y3", "y5"}
DOMAINS = {"general", "computing", "environmental_technology", "medicine"}


def domain_segment(domain: str) -> Path:
    if domain == "general":
        return Path("general")
    return Path("domain") / domain


def sequence_dir(domain: str, window: str) -> Path:
    if window not in WINDOW_TOKENS:
        raise ValueError(f"Unsupported window: {window}")
    return SEQUENCE_ROOT / domain_segment(domain) / window


def network_dir(domain: str, window: str) -> Path:
    if window not in WINDOW_TOKENS:
        raise ValueError(f"Unsupported window: {window}")
    return NETWORK_ROOT / domain_segment(domain) / window


def sequence_network_dir(domain: str, window: str) -> Path:
    if window not in WINDOW_TOKENS:
        raise ValueError(f"Unsupported window: {window}")
    return SEQUENCE_NETWORK_ROOT / domain_segment(domain) / window


def patent_panel_dir(domain: str) -> Path:
    return PANEL_ROOT / "patent_count" / domain_segment(domain)


def centrality_panel_dir(metric: str, domain: str) -> Path:
    return PANEL_ROOT / "centrality" / metric / domain_segment(domain)


def dataset_catalog_path() -> Path:
    return DATA_DOC_ROOT / "dataset_catalog.csv"


def lookup_by_filename(filename: str) -> Path:
    """
    Resolve the migrated path for a known filename using dataset_catalog.csv.
    Raises FileNotFoundError if not found.
    """
    catalog = dataset_catalog_path()
    if not catalog.exists():
        raise FileNotFoundError(f"Dataset catalog not found: {catalog}")

    with catalog.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            path = row.get("path", "")
            if path.endswith(f"/{filename}"):
                return PROJECT_ROOT / path

    raise FileNotFoundError(f"Filename not found in dataset catalog: {filename}")
