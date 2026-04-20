"""
@Author  : Yuqi Liang 梁彧祺, Jan Meyerhoff-Liang
@File    : test_centrality_cross_format.py
@Time    : 20/02/2026 18:31
@Desc    :

These tests verify that centrality measures (degree, betweenness, PageRank)
are consistent across different tabular representations, including:

- wide trajectory tables
- long panel tables (``*_panel_data``)
- sequence–network (numeric) trajectories
- panel centrality datasets

The checks compare values across formats for the same (city_id, year) keys,
without re-computing centrality measures (e.g. via NetworkX).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from constants import (
    ANALYSIS_READY_DIR,
    END_YEAR,
    ENTITY_COLS_WITH_CITY_ID,
    INTERMEDIATE_SEQNET_DIR,
    START_YEAR,
)


# ---------------------------------------------------------------------------
# Paths: intermediate numeric trajectories vs released panel/centrality long tables
#
# Each case pairs (A) a wide numeric CSV under 01_intermediate/.../sequence_network/
# with (B) the matching long panel under 02_analysis_ready/panel/centrality/...
# When both exist, every finite numeric value must appear on both sides for the
# same (city_id, year); this catches accidental re-exports or column mis-labeling.
# ---------------------------------------------------------------------------
INTERMEDIATE_VS_RELEASE_PANEL_CASES = [
    {
        "id": "general-degree",
        "traj": ("general", "degree_city_normalized_degree_centrality_trajectories.csv"),
        "panel": (
            "panel",
            "centrality",
            "degree",
            "general",
            "city_normalized_degree_centrality_panel_data.csv",
        ),
        "value_col": "normalized_degree_centrality",
    },
    {
        "id": "general-betweenness",
        "traj": ("general", "betweenness_city_normalized_betweenness_centrality_trajectories.csv"),
        "panel": (
            "panel",
            "centrality",
            "betweenness",
            "general",
            "city_normalized_betweenness_centrality_panel_data.csv",
        ),
        "value_col": "normalized_betweenness_centrality",
    },
    {
        "id": "general-pagerank",
        "traj": ("general", "pagerank_city_pagerank_centrality_trajectories.csv"),
        "panel": (
            "panel",
            "centrality",
            "pagerank",
            "general",
            "city_pagerank_centrality_panel_data.csv",
        ),
        "value_col": "pagerank_centrality",
    },
    {
        "id": "computing-degree",
        "traj": ("computing", "degree_city_normalized_degree_centrality_trajectories_computing.csv"),
        "panel": (
            "panel",
            "centrality",
            "degree",
            "domain",
            "computing",
            "city_normalized_degree_centrality_panel_data_computing.csv",
        ),
        "value_col": "normalized_degree_centrality",
    },
    {
        "id": "computing-betweenness",
        "traj": (
            "computing",
            "betweenness_city_normalized_betweenness_centrality_trajectories_computing.csv",
        ),
        "panel": (
            "panel",
            "centrality",
            "betweenness",
            "domain",
            "computing",
            "city_normalized_betweenness_centrality_panel_data_computing.csv",
        ),
        "value_col": "normalized_betweenness_centrality",
    },
    {
        "id": "computing-pagerank",
        "traj": ("computing", "pagerank_city_pagerank_centrality_trajectories_computing.csv"),
        "panel": (
            "panel",
            "centrality",
            "pagerank",
            "domain",
            "computing",
            "city_pagerank_centrality_panel_data_computing.csv",
        ),
        "value_col": "pagerank_centrality",
    },
    {
        "id": "medicine-degree",
        "traj": ("medicine", "degree_city_normalized_degree_centrality_trajectories_medicine.csv"),
        "panel": (
            "panel",
            "centrality",
            "degree",
            "domain",
            "medicine",
            "city_normalized_degree_centrality_panel_data_medicine.csv",
        ),
        "value_col": "normalized_degree_centrality",
    },
    {
        "id": "medicine-betweenness",
        "traj": ("medicine", "betweenness_city_normalized_betweenness_centrality_trajectories_medicine.csv"),
        "panel": (
            "panel",
            "centrality",
            "betweenness",
            "domain",
            "medicine",
            "city_normalized_betweenness_centrality_panel_data_medicine.csv",
        ),
        "value_col": "normalized_betweenness_centrality",
    },
    {
        "id": "medicine-pagerank",
        "traj": ("medicine", "pagerank_city_pagerank_centrality_trajectories_medicine.csv"),
        "panel": (
            "panel",
            "centrality",
            "pagerank",
            "domain",
            "medicine",
            "city_pagerank_centrality_panel_data_medicine.csv",
        ),
        "value_col": "pagerank_centrality",
    },
    {
        "id": "environmental_technology-degree",
        "traj": (
            "environmental_technology",
            "degree_city_normalized_degree_centrality_trajectories_environmental_technology.csv",
        ),
        "panel": (
            "panel",
            "centrality",
            "degree",
            "domain",
            "environmental_technology",
            "city_normalized_degree_centrality_panel_data_environmental_technology.csv",
        ),
        "value_col": "normalized_degree_centrality",
    },
    {
        "id": "environmental_technology-betweenness",
        "traj": (
            "environmental_technology",
            "betweenness_city_normalized_betweenness_centrality_trajectories_environmental_technology.csv",
        ),
        "panel": (
            "panel",
            "centrality",
            "betweenness",
            "domain",
            "environmental_technology",
            "city_normalized_betweenness_centrality_panel_data_environmental_technology.csv",
        ),
        "value_col": "normalized_betweenness_centrality",
    },
    {
        "id": "environmental_technology-pagerank",
        "traj": (
            "environmental_technology",
            "pagerank_city_pagerank_centrality_trajectories_environmental_technology.csv",
        ),
        "panel": (
            "panel",
            "centrality",
            "pagerank",
            "domain",
            "environmental_technology",
            "city_pagerank_centrality_panel_data_environmental_technology.csv",
        ),
        "value_col": "pagerank_centrality",
    },
]


def _domain_suffix(domain: str) -> str:
    """File suffix for domain-specific network CSVs (empty string for the general build)."""
    return "" if domain == "general" else f"_{domain}"


def _annual_network_metric_paths(domain: str, metric_stem: str):
    """
    Return (wide_trajectory_path, long_panel_path) for annual network centralities.

    ``metric_stem`` is the middle token in filenames: ``degree``, ``betweenness``,
    or ``pagerank`` (e.g. ``city_degree_centrality_trajectories*.csv``).
    """
    suf = _domain_suffix(domain)
    if domain == "general":
        root = ANALYSIS_READY_DIR / "network" / "general" / "annual" / metric_stem
    else:
        root = ANALYSIS_READY_DIR / "network" / "domain" / domain / "annual" / metric_stem
    traj = root / f"city_{metric_stem}_centrality_trajectories{suf}.csv"
    panel = root / f"city_{metric_stem}_centrality_panel_data{suf}.csv"
    return traj, panel


def _value_column(metric_stem: str) -> str:
    """Column name used in the long ``*_panel_data.csv`` files for each metric."""
    return {
        "degree": "degree_centrality",
        "betweenness": "betweenness_centrality",
        "pagerank": "pagerank_centrality",
    }[metric_stem]


def _wide_centrality_to_long(wide: pd.DataFrame) -> pd.DataFrame:
    """
    Melt a wide trajectory (one column per calendar year) to (city_id, year, value).

    Only integer year labels between START_YEAR and END_YEAR are melted so stray
    helper columns, if any, cannot silently enter the comparison.
    """
    year_cols = [
        c
        for c in wide.columns
        if c not in ENTITY_COLS_WITH_CITY_ID and str(c).isdigit() and START_YEAR <= int(c) <= END_YEAR
    ]
    if not year_cols:
        raise AssertionError("No year columns found in wide centrality file")
    melted = wide.melt(
        id_vars=["city_id"],
        value_vars=year_cols,
        var_name="year",
        value_name="value_traj",
    )
    melted["year"] = pd.to_numeric(melted["year"], errors="coerce").astype("Int64")
    melted["value_traj"] = pd.to_numeric(melted["value_traj"], errors="coerce")
    return melted


def _assert_numeric_overlay_matches(
    traj_long: pd.DataFrame,
    panel_slim: pd.DataFrame,
    case_label: str,
    atol: float = 1e-5,
) -> None:
    """
    After an outer merge on (city_id, year), require:

    1. The set of rows with a finite trajectory value equals the set with a finite
       panel value (no value on one side only).
    2. Where both are finite, absolute differences are below ``atol``.

    This is stricter than ``inner`` merge totals: it forbids masked or shifted data.
    """
    merged = traj_long.merge(panel_slim, on=["city_id", "year"], how="outer")
    traj_set = merged["value_traj"].notna()
    pan_set = merged["value_pan"].notna()
    assert not (traj_set & ~pan_set).any(), (
        f"{case_label}: trajectory has numeric values where panel is null "
        f"({int((traj_set & ~pan_set).sum())} rows)"
    )
    assert not (~traj_set & pan_set).any(), (
        f"{case_label}: panel has numeric values where trajectory is null "
        f"({int((~traj_set & pan_set).sum())} rows)"
    )
    both = traj_set & pan_set
    diff = np.abs(merged.loc[both, "value_traj"].to_numpy() - merged.loc[both, "value_pan"].to_numpy())
    assert (diff < atol).all(), f"{case_label}: max |trajectory - panel| = {float(diff.max())}"


def _skip_if_missing(path):
    if not path.exists():
        pytest.skip(f"Data file not found: {path}")


@pytest.mark.parametrize(
    "domain",
    ["general", "computing", "medicine", "environmental_technology"],
)
@pytest.mark.parametrize("metric_stem", ["degree", "betweenness", "pagerank"])
def test_network_wide_trajectory_matches_long_panel_and_city_id(domain, metric_stem):
    """
    Released annual network centralities: wide ``*_trajectories`` vs long ``*_panel_data``.

    Part A — numeric overlay (paper: measures consistent across tabular layouts):
        Melt the wide file and compare to the long panel on (city_id, year).

    Part B — ``city_id`` convention (paper: composite stable identifier):
        ``city_id`` must equal ``<city>_<country_code>`` with trimmed strings, so
        downstream joins cannot accidentally mix homonymous cities across countries.
    """
    traj_path, panel_path = _annual_network_metric_paths(domain, metric_stem)
    _skip_if_missing(traj_path)
    _skip_if_missing(panel_path)

    wide = pd.read_csv(traj_path, encoding="utf-8", low_memory=False)
    panel = pd.read_csv(panel_path, encoding="utf-8", low_memory=False)
    assert "city_id" in wide.columns and "city_id" in panel.columns
    vcol = _value_column(metric_stem)
    assert vcol in panel.columns

    expected_id = (
        wide["city"].astype(str).str.strip() + "_" + wide["country_code"].astype(str).str.strip()
    )
    assert (wide["city_id"].astype(str) == expected_id).all(), (
        f"{domain}/{metric_stem}: city_id must match city_country_code composite"
    )

    traj_long = _wide_centrality_to_long(wide)
    panel_slim = panel[["city_id", "year", vcol]].rename(columns={vcol: "value_pan"})
    panel_slim["year"] = pd.to_numeric(panel_slim["year"], errors="coerce").astype("Int64")
    panel_slim["value_pan"] = pd.to_numeric(panel_slim["value_pan"], errors="coerce")

    _assert_numeric_overlay_matches(traj_long, panel_slim, f"{domain}/{metric_stem}")


@pytest.mark.parametrize("case", INTERMEDIATE_VS_RELEASE_PANEL_CASES, ids=lambda c: c["id"])
def test_intermediate_numeric_sequence_network_matches_release_panel_centrality(case):
    """
    Numeric sequence--network trajectories (``01_intermediate``) vs panel centrality (``02``).

    Rationale:
        The discrete sequence--network CSVs in ``02_analysis_ready`` are derived
        from these numeric trajectories. The long ``panel/centrality`` files are
        another export of the same numbers. If intermediate files are absent (e.g.
        only Zenodo ``02_analysis_ready`` was downloaded), the test is skipped.
    """
    traj_path = INTERMEDIATE_SEQNET_DIR.joinpath(*case["traj"])
    panel_path = ANALYSIS_READY_DIR.joinpath(*case["panel"])
    if not traj_path.exists() or not panel_path.exists():
        pytest.skip(f"Missing intermediate and/or release file for case {case['id']}")

    wide = pd.read_csv(traj_path, encoding="utf-8", low_memory=False)
    panel = pd.read_csv(panel_path, encoding="utf-8", low_memory=False)
    col = case["value_col"]
    assert col in panel.columns, f"{case['id']}: panel missing column {col}"

    traj_long = _wide_centrality_to_long(wide)
    panel_slim = panel[["city_id", "year", col]].rename(columns={col: "value_pan"})
    panel_slim["year"] = pd.to_numeric(panel_slim["year"], errors="coerce").astype("Int64")
    panel_slim["value_pan"] = pd.to_numeric(panel_slim["value_pan"], errors="coerce")

    _assert_numeric_overlay_matches(traj_long, panel_slim, case["id"])


@pytest.mark.parametrize(
    "metric_stem",
    ["degree", "betweenness", "pagerank"],
    ids=lambda m: f"city_network_nodes-{m}",
)
def test_city_network_nodes_schema_and_uniqueness(metric_stem):
    """
    Collaborator node lists used when building annual graphs.

    Expected identifiers (paper: node files contain the expected keys):
        At minimum ``year``, ``city`` (label), and ``country`` (country name as in
        the upstream geocoding table). Rows must be unique on the composite key so
        the same physical node is not duplicated within a year.
    """
    nodes_path = (
        ANALYSIS_READY_DIR / "network" / "general" / "annual" / metric_stem / "city_network_nodes.csv"
    )
    _skip_if_missing(nodes_path)
    df = pd.read_csv(nodes_path, encoding="utf-8", low_memory=False)
    for col in ("year", "city", "country"):
        assert col in df.columns, f"{metric_stem}: city_network_nodes missing column {col}"
    assert df[["year", "city", "country"]].isna().sum().sum() == 0, (
        f"{metric_stem}: unexpected nulls in key columns"
    )
    key = (
        df["year"].astype(int).astype(str)
        + "|"
        + df["city"].astype(str).str.strip()
        + "|"
        + df["country"].astype(str).str.strip()
    )
    assert key.nunique() == len(df), f"{metric_stem}: duplicate (year, city, country) rows"
