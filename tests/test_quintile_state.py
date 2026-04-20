"""
@Author  : Yuqi Liang 梁彧祺
@File    : test_quintile_state.py
@Time    : 12/02/2026 23:08
@Desc    :

Integrity checks for quintile-based sequence state data.

These tests verify that categorical states derived from patent counts are
correctly defined and internally consistent across years.

The checks cover:
- zero patent counts mapped to state 0 (or no-patent marker)
- non-zero states restricted to the range {1–5}
- consistency between stored states and recomputed quintile assignments
- at most five distinct non-zero states per year
"""

import pytest
import pandas as pd
import numpy as np

from constants import (
    WIDE_SEQUENCE_CSV,
    QUINTILE_SEQUENCE_CSV,
    ENTITY_COLS,
    START_YEAR,
    END_YEAR,
)


def _skip_if_missing(*paths):
    for p in paths:
        if not p.exists():
            pytest.skip(f"Data file not found: {p}")


def _get_year_cols(df):
    year_cols = [c for c in df.columns if c not in ENTITY_COLS and str(c).isdigit()]
    return sorted(year_cols, key=int)


def assign_quintile_state(value, thresholds):
    """
    Replicate pipeline logic: 0 or NaN -> state 0; else assign 1-5 by thresholds.
    thresholds: [20th, 40th, 60th, 80th] percentiles for that year.
    """
    if pd.isna(value) or value <= 0:
        return 0
    t = np.asarray(thresholds)
    if t is None or len(t) == 0:
        return 0
    if value <= t[0]:
        return 1
    if value <= t[1]:
        return 2
    if value <= t[2]:
        return 3
    if value <= t[3]:
        return 4
    return 5


@pytest.fixture(scope="module")
def numeric_df():
    _skip_if_missing(WIDE_SEQUENCE_CSV)
    return pd.read_csv(WIDE_SEQUENCE_CSV, encoding="utf-8")


@pytest.fixture(scope="module")
def quintile_df():
    _skip_if_missing(QUINTILE_SEQUENCE_CSV)
    return pd.read_csv(QUINTILE_SEQUENCE_CSV, encoding="utf-8")


def test_zero_patent_count_implies_state_zero(numeric_df, quintile_df):
    """Where numeric patent count is 0, state must be 0 or NaN (no-patent)."""
    year_cols = _get_year_cols(numeric_df)
    assert _get_year_cols(quintile_df) == year_cols, "Quintile and numeric year columns should match"

    label_to_num = {"Very Low": 1, "Low": 2, "Medium": 3, "High": 4, "Very High": 5}

    def to_state_num(s):
        if pd.isna(s) or s == "" or (isinstance(s, (int, float)) and s == 0):
            return 0
        if isinstance(s, str) and s.strip() == "No patents":
            return 0
        if isinstance(s, str) and s.strip() in label_to_num:
            return label_to_num[s.strip()]
        try:
            v = int(float(s))
            return v if v in (0, 1, 2, 3, 4, 5) else 0
        except (ValueError, TypeError):
            return 0

    for y in year_cols:
        if y not in quintile_df.columns:
            continue
        num_vals = pd.to_numeric(numeric_df[y], errors="coerce").fillna(0)
        state_vals = quintile_df[y]
        state_numeric = state_vals.apply(to_state_num)
        zero_count_mask = (num_vals <= 0) | num_vals.isna()
        state_at_zero = state_numeric[zero_count_mask]
        invalid = state_at_zero[state_at_zero > 0]
        assert invalid.empty, (
            f"Year {y}: {len(invalid)} rows have patent_count<=0 but state in 1-5: {invalid.values[:5]}"
        )


def test_nonzero_state_in_one_to_five(quintile_df):
    """Any non-null, non-zero state must be in {1, 2, 3, 4, 5} or a known label."""
    year_cols = _get_year_cols(quintile_df)
    valid_states = {1, 2, 3, 4, 5, 0}
    label_to_num = {"Very Low": 1, "Low": 2, "Medium": 3, "High": 4, "Very High": 5}
    valid_labels = set(label_to_num) | {"No patents"}

    for y in year_cols:
        col = quintile_df[y]
        for v in col.dropna().unique():
            if isinstance(v, (int, float)):
                if np.isnan(v):
                    continue
                assert int(v) in valid_states, f"Year {y}: invalid state value {v}"
            elif isinstance(v, str):
                v = v.strip()
                assert v in valid_labels or v in {str(s) for s in valid_states}, f"Year {y}: unknown state label {v!r}"


def test_quintile_deterministic_vs_recomputed(numeric_df, quintile_df):
    """
    Recompute quintile state from numeric counts using same rule (percentiles per year).
    Stored state should match recomputed state for each (city, year). Boundary rules:
    rank-based assignment with deterministic tie-break; when using qcut, duplicates='drop'.
    """
    year_cols = _get_year_cols(numeric_df)
    label_to_num = {"Very Low": 1, "Low": 2, "Medium": 3, "High": 4, "Very High": 5}

    def stored_to_num(x):
        if pd.isna(x) or x == "" or x == "No patents":
            return 0
        if isinstance(x, str):
            return label_to_num.get(x.strip(), 0)
        try:
            return int(x) if x in (0, 1, 2, 3, 4, 5) else 0
        except (ValueError, TypeError):
            return 0

    for y in year_cols:
        counts = pd.to_numeric(numeric_df[y], errors="coerce")
        non_zero = counts[counts > 0]
        if len(non_zero) == 0:
            continue
        thresholds = np.percentile(non_zero, [20, 40, 60, 80])
        recomputed = counts.apply(lambda x: assign_quintile_state(x, thresholds))

        stored = quintile_df[y]
        stored_num = stored.apply(stored_to_num).astype(int)

        diff = (recomputed - stored_num).abs()
        mismatches = diff[diff > 0]
        assert len(mismatches) == 0, (
            f"Year {y}: {len(mismatches)} city-year states differ from recomputed quintile. "
            f"Sample indices: {mismatches.head(5).index.tolist()}"
        )


def test_quintile_distinct_states_per_year_at_most_five(quintile_df):
    """
    Per year, the number of distinct non-zero states must be at most 5.
    In years with very few non-zero cities, quintiles may collapse; stored states
    must still be in {0, 1, 2, 3, 4, 5} and zero count implies state 0 (tested elsewhere).
    """
    year_cols = _get_year_cols(quintile_df)
    label_to_num = {"Very Low": 1, "Low": 2, "Medium": 3, "High": 4, "Very High": 5}

    def to_state_num(s):
        if pd.isna(s) or s == "" or (isinstance(s, (int, float)) and s == 0):
            return 0
        if isinstance(s, str) and s.strip() == "No patents":
            return 0
        if isinstance(s, str) and s.strip() in label_to_num:
            return label_to_num[s.strip()]
        try:
            v = int(float(s))
            return v if v in (0, 1, 2, 3, 4, 5) else None
        except (ValueError, TypeError):
            return None

    for y in year_cols:
        if y not in quintile_df.columns:
            continue
        states = quintile_df[y].apply(to_state_num)
        valid = states.dropna()
        non_zero_states = valid[valid > 0].unique()
        assert len(non_zero_states) <= 5, (
            f"Year {y}: expected at most 5 distinct non-zero states, got {len(non_zero_states)}: {non_zero_states}"
        )
