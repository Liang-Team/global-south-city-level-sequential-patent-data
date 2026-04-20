"""
@Author  : Yuqi Liang 梁彧祺, Jan Meyerhoff-Liang
@File    : test_cross_format.py
@Time    : 11/02/2026 11:31
@Desc    :

Consistency checks between wide patent trajectories and panel datasets.

These tests verify that patent counts are preserved when converting between
wide (one column per year) and long panel formats. They also ensure that
(city_id, year) forms a valid key with no duplicates or missing entries.

Specifically, the checks cover:
- equality of total patent counts across formats
- matching number of (entity, year) observations
- uniqueness of (city_id, year) keys
- consistency of the full (entity * year) grid between formats
"""

import pytest
import pandas as pd

from constants import (
    WIDE_SEQUENCE_CSV,
    PANEL_ANNUAL_CSV,
    PANEL_3Y_CSV,
    PANEL_5Y_CSV,
    ENTITY_COLS,
)


def _skip_if_missing(*paths):
    for p in paths:
        if not p.exists():
            pytest.skip(f"Data file not found: {p}")


def _get_year_cols(df):
    year_cols = [c for c in df.columns if c not in ENTITY_COLS and str(c).isdigit()]
    return sorted(year_cols, key=int)


def _patent_mass_allclose(wide_total: float, panel_total: float, rtol: float = 1e-5, atol: float = 1.0) -> bool:
    """
    Compare aggregate patent mass across formats.

    Annual wide vs annual panel still uses a tight absolute check elsewhere. Multi-year
    panels can differ from the wide annual sum by a few counts when the wide table
    comes from ``01_intermediate`` while the 3y/5y panel only exists under
    ``02_analysis_ready`` (independent CSV export / rounding).
    """
    scale = max(abs(wide_total), abs(panel_total), 1.0)
    return abs(wide_total - panel_total) <= atol + rtol * scale


@pytest.fixture(scope="module")
def wide_df():
    _skip_if_missing(WIDE_SEQUENCE_CSV)
    return pd.read_csv(WIDE_SEQUENCE_CSV, encoding="utf-8")


@pytest.fixture(scope="module")
def panel_annual_df():
    _skip_if_missing(PANEL_ANNUAL_CSV)
    return pd.read_csv(PANEL_ANNUAL_CSV, encoding="utf-8")


def test_panel_annual_sum_equals_wide_sum(wide_df, panel_annual_df):
    """Sum of patent_count in annual panel must equal sum of all year columns in wide format."""
    year_cols = _get_year_cols(wide_df)
    wide_total = wide_df[year_cols].sum().sum()
    assert "patent_count" in panel_annual_df.columns
    panel_total = panel_annual_df["patent_count"].sum()
    # Allow tiny float difference
    assert abs(wide_total - panel_total) < 1e-6, (
        f"Wide total {wide_total} != panel total {panel_total}"
    )


def test_panel_annual_city_year_count_matches_wide(wide_df, panel_annual_df):
    """Number of (city, year) rows in panel must equal cities x years in wide."""
    year_cols = _get_year_cols(wide_df)
    n_cities = len(wide_df)
    n_years = len(year_cols)
    expected_rows = n_cities * n_years
    panel_rows = len(panel_annual_df)
    assert panel_rows == expected_rows, (
        f"Panel rows {panel_rows} != wide cities x years {expected_rows} ({n_cities} x {n_years})"
    )


def test_panel_3y_sum_equals_wide_sum(wide_df):
    """3-year panel total patent_count must match the wide annual mass (relative tolerance)."""
    _skip_if_missing(PANEL_3Y_CSV)
    panel_3y = pd.read_csv(PANEL_3Y_CSV, encoding="utf-8")
    year_cols = _get_year_cols(wide_df)
    wide_total = float(wide_df[year_cols].sum().sum())
    panel_total = float(panel_3y["patent_count"].sum())
    assert _patent_mass_allclose(wide_total, panel_total), (
        f"Wide total {wide_total} vs 3y panel total {panel_total} exceeds relative tolerance"
    )


def test_panel_5y_sum_equals_wide_sum(wide_df):
    """5-year panel total patent_count must match the wide annual mass (relative tolerance)."""
    _skip_if_missing(PANEL_5Y_CSV)
    panel_5y = pd.read_csv(PANEL_5Y_CSV, encoding="utf-8")
    year_cols = _get_year_cols(wide_df)
    wide_total = float(wide_df[year_cols].sum().sum())
    panel_total = float(panel_5y["patent_count"].sum())
    assert _patent_mass_allclose(wide_total, panel_total), (
        f"Wide total {wide_total} vs 5y panel total {panel_total} exceeds relative tolerance"
    )


def test_panel_entity_year_unique(panel_annual_df):
    """
    Each (city_id, year) or (city, country_code, year) must appear at most once in the panel.
    """
    assert "year" in panel_annual_df.columns
    if "city_id" in panel_annual_df.columns:
        key = ["city_id", "year"]
    else:
        key = ["city", "country_code", "year"]
    for c in key:
        if c not in panel_annual_df.columns:
            pytest.skip(f"Panel missing column {c}")
    n_rows = len(panel_annual_df)
    n_unique = panel_annual_df[key].drop_duplicates().shape[0]
    assert n_rows == n_unique, (
        f"Panel has duplicate (entity, year): {n_rows} rows but {n_unique} unique keys"
    )


def test_wide_panel_bidirectional_traceability(wide_df, panel_annual_df):
    """
    Each wide-format row corresponds to one entity (city + country_code or city_id).
    The set of (entity, year) in the panel must equal the set from wide (each entity x each year).
    """
    year_cols = _get_year_cols(wide_df)
    years_int = [int(y) for y in year_cols]
    if "city_id" in panel_annual_df.columns:
        panel_keys = set(
            zip(
                panel_annual_df["city_id"].astype(str),
                panel_annual_df["year"].astype(int),
            )
        )
        wide_id = wide_df["city"].astype(str) + "_" + wide_df["country_code"].astype(str)
        wide_entities = set(
            (eid, y) for eid in wide_id for y in years_int
        )
    else:
        panel_keys = set(
            zip(
                panel_annual_df["city"].astype(str),
                panel_annual_df["country_code"].astype(str),
                panel_annual_df["year"].astype(int),
            )
        )
        wide_entities = set(
            (row["city"], row["country_code"], y)
            for _, row in wide_df.iterrows()
            for y in years_int
        )
    assert panel_keys == wide_entities, (
        f"Panel (entity, year) set does not match wide: "
        f"panel has {len(panel_keys)} keys, wide grid has {len(wide_entities)}; "
        f"symmetric diff size {len(panel_keys ^ wide_entities)}"
    )
