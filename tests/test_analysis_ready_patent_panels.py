"""
@Author  : Yuqi Liang 梁彧祺, Jan Meyerhoff-Liang
@File    : test_analysis_ready_patent_panels.py
@Time    : 22/02/2026 09:13
@Desc    :

Integrity checks for analysis-ready patent_count panel datasets.

These tests verify that the released panel data under
``data/02_analysis_ready/panel/patent_count`` are internally consistent and
compatible with the corresponding wide trajectory tables when available.

The checks cover:
- consistency of total patent counts across formats
- agreement between released and cleaned panel copies (when both exist)
- valid schema, year ranges, and non-negative values
- uniqueness of (city_id, year) keys
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from constants import (
    END_YEAR,
    ENTITY_COLS,
    RELEASE_PANEL_PATENT_DIR,
    START_YEAR,
    PANEL_ANNUAL_CSV,
    PANEL_3Y_CSV,
    PANEL_5Y_CSV,
    WIDE_SEQUENCE_CSV,
)


def _skip_if_missing(path):
    if not path.exists():
        pytest.skip(f"Data file not found: {path}")


def _rel_allclose(a: float, b: float, rtol: float = 1e-5, atol: float = 1.0) -> bool:
    """True if *a* and *b* are close in a relative sense (stable for large totals)."""
    scale = max(abs(a), abs(b), 1.0)
    return abs(a - b) <= atol + rtol * scale


def _wide_year_columns(df: pd.DataFrame) -> list:
    """Return sorted calendar-year column names in a patent trajectory wide table."""
    cols = [c for c in df.columns if c not in ENTITY_COLS and str(c).isdigit()]
    return sorted(cols, key=int)


@pytest.fixture(scope="module")
def release_general_annual():
    path = RELEASE_PANEL_PATENT_DIR / "general" / "general_annual_panel_data.csv"
    _skip_if_missing(path)
    return pd.read_csv(path, encoding="utf-8", low_memory=False)


def test_release_general_annual_matches_cleaned_panel_when_both_exist(release_general_annual):
    """
    Mirror check: ``02_analysis_ready`` general annual panel vs ``cleaned_data`` export.

    Purpose:
        Some workflows keep the canonical panel under ``data/cleaned_data/...`` while
        the Zenodo-style bundle duplicates the same table under ``02_analysis_ready``.
        When **both** files exist in a full checkout, every (city_id, year) patent_count
        must match within a tight tolerance; otherwise one side was regenerated without
        the other.
    """
    if not PANEL_ANNUAL_CSV.exists():
        pytest.skip(f"Cleaned-data panel not found for mirror check: {PANEL_ANNUAL_CSV}")

    cleaned = pd.read_csv(PANEL_ANNUAL_CSV, encoding="utf-8", low_memory=False)
    rel = release_general_annual
    assert {"city_id", "year", "patent_count"}.issubset(rel.columns)
    assert {"city_id", "year", "patent_count"}.issubset(cleaned.columns)

    merged = rel.merge(cleaned, on=["city_id", "year"], suffixes=("_rel", "_cln"), how="outer")
    both = merged["patent_count_rel"].notna() & merged["patent_count_cln"].notna()
    assert both.all(), (
        "Row keys differ between release and cleaned annual panels "
        f"(only release: {(merged['patent_count_cln'].isna() & merged['patent_count_rel'].notna()).sum()}, "
        f"only cleaned: {(merged['patent_count_rel'].isna() & merged['patent_count_cln'].notna()).sum()})"
    )
    diff = np.abs(merged["patent_count_rel"] - merged["patent_count_cln"])
    assert (diff < 1e-4).all(), f"Max |release - cleaned| patent_count = {float(diff.max())}"


def test_release_general_patent_totals_match_wide_sequence_when_available(release_general_annual):
    """
    Release ``general_*_panel_data`` tables carry the same overall patent mass as the
    numeric wide trajectory when the latter is available locally.

    We allow a small relative gap (``rtol=1e-5``) because multi-step CSV IO and
    proportional city shares can introduce harmless rounding at the 1e-6 scale
    while still catching large pipeline mistakes.
    """
    if not WIDE_SEQUENCE_CSV.exists():
        pytest.skip(f"Wide sequence not found: {WIDE_SEQUENCE_CSV}")

    wide = pd.read_csv(WIDE_SEQUENCE_CSV, encoding="utf-8", low_memory=False)
    year_cols = _wide_year_columns(wide)
    wide_total = float(wide[year_cols].sum().sum())
    annual_total = float(release_general_annual["patent_count"].sum())
    assert _rel_allclose(wide_total, annual_total), (
        f"Wide total {wide_total} != release annual panel total {annual_total}"
    )

    for rel_name, cleaned_fallback in (
        ("general_3y_panel_data.csv", PANEL_3Y_CSV),
        ("general_5y_panel_data.csv", PANEL_5Y_CSV),
    ):
        rel_path = RELEASE_PANEL_PATENT_DIR / "general" / rel_name
        if rel_path.exists():
            sub = pd.read_csv(rel_path, encoding="utf-8", low_memory=False)
        elif cleaned_fallback.exists():
            sub = pd.read_csv(cleaned_fallback, encoding="utf-8", low_memory=False)
        else:
            pytest.skip(f"No 3y/5y panel at {rel_path} or {cleaned_fallback}")
        assert "patent_count" in sub.columns
        sub_total = float(sub["patent_count"].sum())
        assert _rel_allclose(wide_total, sub_total), (
            f"{rel_name}: wide total {wide_total} != panel total {sub_total}"
        )


@pytest.mark.parametrize(
    "domain,filename",
    [
        ("computing", "computing_annual_panel_data.csv"),
        ("medicine", "medicine_annual_panel_data.csv"),
        ("environmental_technology", "environmental_technology_annual_panel_data.csv"),
    ],
)
def test_release_domain_annual_patent_panel_schema(domain, filename):
    """
    Technology-specific annual panels: keys, year range, and non-negative counts.

    These files underpin domain sequence and network builds described in the paper;
    duplicate (city_id, year) rows would invalidate any panel regression using the data.
    """
    path = RELEASE_PANEL_PATENT_DIR / "domain" / domain / filename
    _skip_if_missing(path)
    df = pd.read_csv(path, encoding="utf-8", low_memory=False)
    assert {"city_id", "city", "country_code", "year", "patent_count"}.issubset(df.columns)
    years = pd.to_numeric(df["year"], errors="coerce")
    assert years.notna().all(), f"{domain}: invalid year values"
    assert years.min() >= START_YEAR and years.max() <= END_YEAR, f"{domain}: year out of range"
    assert df["patent_count"].min() >= -1e-9, f"{domain}: negative patent_count"
    dup = df.duplicated(subset=["city_id", "year"]).sum()
    assert dup == 0, f"{domain}: found {dup} duplicate (city_id, year) rows"
