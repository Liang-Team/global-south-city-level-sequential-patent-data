"""
@Author  : Yuqi Liang 梁彧祺, Jan Meyerhoff-Liang
@File    : test_filtering.py
@Time    : 11/02/2026 18:49
@Desc    :

Integrity checks for the filtered inventor-level Global South dataset.

These tests verify that the dataset satisfies the expected filtering rules
and basic data integrity constraints.

The checks cover:
- country_code restricted to the Global South set
- filing years within the study period
- non-null and non-empty identifiers (appln_id, person_id)
- consistent mapping between country_code and country_name
"""

import pytest
import pandas as pd

from constants import (
    INVENTOR_GS_CSV,
    GLOBAL_SOUTH_COUNTRY_CODES,
    START_YEAR,
    END_YEAR,
)


def _skip_if_missing():
    if not INVENTOR_GS_CSV.exists():
        pytest.skip(f"Data file not found: {INVENTOR_GS_CSV}")


@pytest.fixture(scope="module")
def df_inventor_gs():
    """Load filtered inventor-level Global South data once per module."""
    _skip_if_missing()
    return pd.read_csv(INVENTOR_GS_CSV, encoding="utf-8", low_memory=False)


def test_all_country_codes_in_global_south(df_inventor_gs):
    """Every row must have country_code in the official Global South code set."""
    assert "country_code" in df_inventor_gs.columns
    codes = df_inventor_gs["country_code"].astype(str).str.strip()
    invalid = codes[~codes.isin(GLOBAL_SOUTH_COUNTRY_CODES)]
    assert invalid.empty, (
        f"Found {len(invalid)} rows with country_code not in Global South: {invalid.unique().tolist()[:20]}"
    )


def test_year_in_range(df_inventor_gs):
    """Filing year must be in [198_YEAR, END_YEAR]."""
    assert "filing_date" in df_inventor_gs.columns
    dates = pd.to_datetime(df_inventor_gs["filing_date"], errors="coerce")
    years = dates.dt.year
    assert years.notna().all(), "Some filing_date values are missing or invalid"
    out_of_range = years[(years < START_YEAR) | (years > END_YEAR)]
    assert out_of_range.empty, (
        f"Found {len(out_of_range)} rows with year outside [{START_YEAR}, {END_YEAR}]: {out_of_range.unique().tolist()}"
    )


def test_appln_id_not_empty(df_inventor_gs):
    """appln_id must be non-null and non-empty."""
    assert "appln_id" in df_inventor_gs.columns
    null_or_empty = df_inventor_gs["appln_id"].isna() | (df_inventor_gs["appln_id"].astype(str).str.strip() == "")
    assert not null_or_empty.any(), f"Found {null_or_empty.sum()} rows with null or empty appln_id"


def test_person_id_not_empty(df_inventor_gs):
    """person_id must be non-null and non-empty."""
    assert "person_id" in df_inventor_gs.columns
    null_or_empty = df_inventor_gs["person_id"].isna() | (df_inventor_gs["person_id"].astype(str).str.strip() == "")
    assert not null_or_empty.any(), f"Found {null_or_empty.sum()} rows with null or empty person_id"


def test_country_code_and_name_consistent(df_inventor_gs):
    """
    For each country_code, all rows should share the same country_name (no conflicting mapping).
    We only check that no (country_code, country_name) pair appears with a different name for the same code.
    """
    if "country_name" not in df_inventor_gs.columns:
        pytest.skip("country_name not in dataset")
    sub = df_inventor_gs[["country_code", "country_name"]].drop_duplicates()
    code_to_names = sub.groupby("country_code")["country_name"].nunique()
    conflicting = code_to_names[code_to_names > 1]
    assert conflicting.empty, (
        f"country_code has multiple country_name values: {conflicting.index.tolist()}"
    )
