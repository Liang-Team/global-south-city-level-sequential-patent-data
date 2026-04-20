"""
@Author  : Yuqi Liang 梁彧祺
@File    : test_sequence.py
@Time    : 13/02/2026 14:01
@Desc    :

Integrity checks for numeric city–year patent trajectory data.

These tests verify that patent counts in the wide-format sequence dataset
are consistent with proportional aggregation from inventor-level data.

The core invariant is that, for each (city, country_code, year), the stored
patent count equals the sum of fractional patent shares assigned to that city.

The checks cover:
- correct aggregation at the (city, country_code, year) level
- consistency between inventor-level shares and wide-format counts
- agreement within a small floating-point tolerance
"""

import pytest
import pandas as pd

from constants import (
    INVENTOR_GS_CSV,
    WIDE_SEQUENCE_CSV,
    ENTITY_COLS,
    START_YEAR,
    END_YEAR,
)


def _skip_if_missing(*paths):
    for p in paths:
        if not p.exists():
            pytest.skip(f"Data file not found: {p}")


@pytest.fixture(scope="module")
def inventor_df():
    _skip_if_missing(INVENTOR_GS_CSV)
    df = pd.read_csv(INVENTOR_GS_CSV, encoding="utf-8", low_memory=False, usecols=["appln_id", "city", "country_code", "filing_date"])
    df["filing_date"] = pd.to_datetime(df["filing_date"], errors="coerce")
    df["year"] = df["filing_date"].dt.year
    return df


@pytest.fixture(scope="module")
def wide_sequence_df():
    _skip_if_missing(WIDE_SEQUENCE_CSV)
    return pd.read_csv(WIDE_SEQUENCE_CSV, encoding="utf-8")


def test_sequence_city_year_matches_inventor_aggregate(inventor_df, wide_sequence_df):
    """
    For each (city, year): wide sequence count equals sum of proportional patent shares.
    
    The pipeline uses proportional shares: if a patent involves multiple cities,
    each city gets 1/num_cities weight. So we compute expected_count as:
    sum(1/num_cities_per_patent) for each (city, country_code, year).
    """
    # Drop rows with missing year or city
    inv = inventor_df.dropna(subset=["year", "city", "country_code", "appln_id"])
    inv = inv[(inv["year"] >= START_YEAR) & (inv["year"] <= END_YEAR)]

    # Match the FIXED data construction logic:
    # The pipeline now aggregates by (city, country_code, year) to properly handle
    # cities with the same name in different countries (e.g., "Camargo" in BR and MX).
    
    # Step 1: Count unique cities per patent (only by city name, not country_code)
    # This matches notebook Step 5.1: groupby(['appln_id', 'year'])['city'].nunique()
    # Note: This counts city names, not (city, country_code) combinations
    city_counts_per_patent = inv.groupby(["appln_id", "year"])["city"].nunique().reset_index()
    city_counts_per_patent.columns = ["appln_id", "year", "num_cities"]
    
    # Step 2: Merge and compute patent_share = 1/num_cities
    inv_with_share = inv.merge(city_counts_per_patent, on=["appln_id", "year"], how="left")
    inv_with_share["patent_share"] = 1.0 / inv_with_share["num_cities"]
    
    # Step 3: Aggregate by (city, country_code, year) - this keeps cities in different countries separate
    # This matches notebook Step 6.2 (FIXED): groupby(['city', 'country_code', 'year'])['patent_share'].sum()
    agg = inv_with_share.groupby(["city", "country_code", "year"], as_index=False)["patent_share"].sum()
    agg = agg.rename(columns={"patent_share": "expected_count"})

    # Wide format: year columns are 1980..2014 (as int or str)
    year_cols = [c for c in wide_sequence_df.columns if c not in ENTITY_COLS and str(c).isdigit()]
    year_cols = sorted(year_cols, key=int)

    # Melt wide to long: (city, country_code, year, sequence_count)
    long = wide_sequence_df.melt(
        id_vars=ENTITY_COLS,
        value_vars=year_cols,
        var_name="year",
        value_name="sequence_count",
    )
    long["year"] = long["year"].astype(int)
    long = long[["city", "country_code", "year", "sequence_count"]]

    # Merge on (city, country_code, year)
    # After the fix, both datasets should have the same (city, country_code) combinations
    merged = long.merge(agg, on=["city", "country_code", "year"], how="outer")
    
    # Treat NaN in sequence_count as 0 (no patents)
    merged["sequence_count"] = pd.to_numeric(merged["sequence_count"], errors="coerce").fillna(0.0)
    merged["expected_count"] = merged["expected_count"].fillna(0.0)

    # Allow small float representation differences (e.g., floating point precision)
    diff = (merged["sequence_count"] - merged["expected_count"]).abs()
    mismatches = merged[diff > 1e-6]
    assert len(mismatches) == 0, (
        f"City-year counts differ: {len(mismatches)} mismatches. "
        f"Sample: {mismatches.head(10).to_dict('records')}"
    )
