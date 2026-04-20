"""
@Author  : Yuqi Liang 梁彧祺, Jan Meyerhoff-Liang
@File    : test_analysis_ready_sequence_network_release.py
@Time    : 18/02/2026 07:27
@Desc    :

Checks for discretised sequence–network datasets in ``02_analysis_ready``.

These tests verify that the sequence–network tables follow the expected wide format:
one row per city, a complete and contiguous set of year columns, and categorical
state values for each year.

The checks focus on:
- uniqueness of ``city_id`` (one row per city)
- completeness and continuity of the year axis
- presence of required identifier columns
- categorical (string) state values in year columns
"""

from __future__ import annotations

import pytest
import pandas as pd

from constants import ANALYSIS_READY_DIR, END_YEAR, ENTITY_COLS_WITH_CITY_ID, START_YEAR


def _skip_if_missing(path):
    if not path.exists():
        pytest.skip(f"Data file not found: {path}")


def _year_columns(df: pd.DataFrame) -> list[str]:
    cols: list[str] = []
    for c in df.columns:
        if c in ENTITY_COLS_WITH_CITY_ID:
            continue
        if str(c).isdigit():
            y = int(c)
            if START_YEAR <= y <= END_YEAR:
                cols.append(str(c))
    return sorted(cols, key=int)


SEQUENCE_NETWORK_DEGREE_ANNUAL_CASES = [
    {
        "id": "general",
        "path": (
            "sequence_network",
            "general",
            "annual",
            "degree_city_normalized_degree_centrality_sequence_annual.csv",
        ),
    },
    {
        "id": "computing",
        "path": (
            "sequence_network",
            "domain",
            "computing",
            "annual",
            "degree_city_normalized_degree_centrality_sequence_annual_computing.csv",
        ),
    },
    {
        "id": "medicine",
        "path": (
            "sequence_network",
            "domain",
            "medicine",
            "annual",
            "degree_city_normalized_degree_centrality_sequence_annual_medicine.csv",
        ),
    },
    {
        "id": "environmental_technology",
        "path": (
            "sequence_network",
            "domain",
            "environmental_technology",
            "annual",
            "degree_city_normalized_degree_centrality_sequence_annual_environmental_technology.csv",
        ),
    },
]


@pytest.mark.parametrize("case", SEQUENCE_NETWORK_DEGREE_ANNUAL_CASES, ids=lambda c: c["id"])
def test_sequence_network_degree_annual_wide_shape(case):
    """
    One representative discretised degree-centrality trajectory per technology slice.

    Expectations:
        * ``city_id`` is unique (wide format = one row per city entity).
        * All calendar years ``START_YEAR``..``END_YEAR`` appear as columns once the
          fixed geography columns are removed.
        * Cells are string-like state labels (or empty / NaN); we only sample dtypes
          to catch accidental numeric columns in a categorical export.
    """
    path = ANALYSIS_READY_DIR.joinpath(*case["path"])
    _skip_if_missing(path)

    header = pd.read_csv(path, encoding="utf-8", nrows=0)
    for col in ENTITY_COLS_WITH_CITY_ID:
        assert col in header.columns, f"{case['id']}: missing column {col}"

    ycols = _year_columns(header)
    years_int = [int(c) for c in ycols]
    # General "all patents" trajectories use the full study window. Technology-specific
    # slices may omit early years when no domain-tagged patents exist yet; we still require
    # a contiguous year axis without holes inside the exported range.
    if case["id"] == "general":
        expected_n_years = END_YEAR - START_YEAR + 1
        assert len(ycols) == expected_n_years, (
            f"{case['id']}: expected {expected_n_years} year columns, found {len(ycols)}"
        )
    else:
        assert years_int == list(range(years_int[0], years_int[-1] + 1)), (
            f"{case['id']}: year columns must be contiguous integers (found gaps in {ycols[:5]} ... {ycols[-5:]})"
        )
        assert START_YEAR <= years_int[0] <= END_YEAR and START_YEAR <= years_int[-1] <= END_YEAR

    city_ids = pd.read_csv(path, encoding="utf-8", usecols=["city_id"], low_memory=False)
    assert city_ids["city_id"].is_unique, (
        f"{case['id']}: duplicate city_id rows in wide sequence--network file"
    )

    sample_col = ycols[len(ycols) // 2]
    df = pd.read_csv(path, encoding="utf-8", usecols=[sample_col], low_memory=False, nrows=5000)
    non_null = df[sample_col].dropna()
    if len(non_null) > 0:
        assert non_null.map(lambda x: isinstance(x, str)).all(), (
            f"{case['id']}: expected string state labels in year column {sample_col}"
        )
