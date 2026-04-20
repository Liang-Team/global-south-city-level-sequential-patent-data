"""
@Author  : Yuqi Liang 梁彧祺, Jan Meyerhoff-Liang
@File    : test_network.py
@Time    : 12/02/2026 13:13
@Desc    :

Automated checks for the collaboration edge list (``data/network_data/``).

It validates:
- Cross-city collaboration network: within-city collaborations are excluded, so
each edge must connect two different cities.
- No duplicate edges: each pair of cities appears at most once per year.
- Edge weights are positive.
- Unweighted: sum of node degrees = 2 * number of edges.
- Weighted: sum of node strengths = 2 * sum(edge weight). Centrality is documented as
  computed on weighted or unweighted graph in nodes metadata / README.
"""

import pytest
import pandas as pd

from constants import CITY_NETWORK_EDGES_CSV


def _edge_country_cols(df: pd.DataFrame):
    """Return standardized country columns for edge endpoints."""
    if {"country_code_1", "country_code_2"}.issubset(df.columns):
        return "country_code_1", "country_code_2"
    if {"country_1", "country_2"}.issubset(df.columns):
        return "country_1", "country_2"
    return None, None


def _skip_if_missing():
    if not CITY_NETWORK_EDGES_CSV.exists():
        pytest.skip(f"Data file not found: {CITY_NETWORK_EDGES_CSV}")


@pytest.fixture(scope="module")
def edges_df():
    _skip_if_missing()
    return pd.read_csv(CITY_NETWORK_EDGES_CSV, encoding="utf-8", low_memory=False)


def test_no_self_loops(edges_df):
    """
    Cross-city network: within-city collaborations are excluded, so every edge must have
    endpoint_1 != endpoint_2.
    """
    assert "city_1" in edges_df.columns and "city_2" in edges_df.columns
    c1 = edges_df["city_1"].astype(str).str.strip()
    c2 = edges_df["city_2"].astype(str).str.strip()
    country_col_1, country_col_2 = _edge_country_cols(edges_df)
    if country_col_1 and country_col_2:
        co1 = edges_df[country_col_1].astype(str).str.strip()
        co2 = edges_df[country_col_2].astype(str).str.strip()
        self_loop = (c1 == c2) & (co1 == co2)
    else:
        self_loop = c1 == c2
    n_self = self_loop.sum()
    assert n_self == 0, (
        f"Found {n_self} self-loop edges (within-city collaborations should be excluded). "
        "Cross-city network requires endpoint_1 != endpoint_2 for every edge."
    )


def test_no_duplicate_edges(edges_df):
    """Each endpoint pair should appear at most once per year."""
    df = edges_df.copy()
    country_col_1, country_col_2 = _edge_country_cols(df)
    if country_col_1 and country_col_2:
        key = ["city_1", country_col_1, "city_2", country_col_2]
    else:
        key = ["city_1", "city_2"]
    if "year" in df.columns:
        key = ["year"] + key
    n_before = len(df)
    n_after = df.drop_duplicates(subset=key).shape[0]
    assert n_before == n_after, f"Found {n_before - n_after} duplicate edge rows (by key)"


def test_weights_positive(edges_df):
    """Edge weights must be positive (and ideally integer)."""
    assert "weight" in edges_df.columns
    w = pd.to_numeric(edges_df["weight"], errors="coerce")
    non_positive = (w <= 0) | w.isna()
    assert not non_positive.any(), f"Found {non_positive.sum()} edges with non-positive or null weight"


def test_degree_sum_equals_twice_num_edges(edges_df):
    """
    Unweighted: sum of node degrees = 2 * number of edges (undirected graph).
    """
    if "year" not in edges_df.columns:
        pytest.skip("No year column in edges file")
    country_col_1, country_col_2 = _edge_country_cols(edges_df)
    if not country_col_1 or not country_col_2:
        pytest.skip("No country columns for city nodes")
    df = edges_df.copy()
    df["city_1"] = df["city_1"].astype(str).str.strip()
    df[country_col_1] = df[country_col_1].astype(str).str.strip()
    df["city_2"] = df["city_2"].astype(str).str.strip()
    df[country_col_2] = df[country_col_2].astype(str).str.strip()

    from_1 = df.groupby(["year", "city_1", country_col_1]).size().reset_index(name="degree")
    from_1 = from_1.rename(columns={"city_1": "city", country_col_1: "country"})
    from_2 = df.groupby(["year", "city_2", country_col_2]).size().reset_index(name="degree")
    from_2 = from_2.rename(columns={"city_2": "city", country_col_2: "country"})
    all_deg = pd.concat([from_1, from_2], ignore_index=True)
    total_degree = all_deg.groupby(["year", "city", "country"])["degree"].sum().reset_index()

    n_edges = len(df)
    sum_degree = total_degree["degree"].sum()
    assert sum_degree == 2 * n_edges, (
        f"Sum of degrees ({sum_degree}) should equal 2 * num_edges ({2 * n_edges})"
    )


def test_strength_sum_equals_twice_weight_sum(edges_df):
    """
    Weighted: sum of node strengths (sum of incident edge weights) = 2 * sum(weight) over all edges.
    """
    assert "weight" in edges_df.columns
    if "year" not in edges_df.columns:
        pytest.skip("No year column in edges file")
    country_col_1, country_col_2 = _edge_country_cols(edges_df)
    if not country_col_1 or not country_col_2:
        pytest.skip("No country columns for city nodes")
    df = edges_df.copy()
    df["city_1"] = df["city_1"].astype(str).str.strip()
    df[country_col_1] = df[country_col_1].astype(str).str.strip()
    df["city_2"] = df["city_2"].astype(str).str.strip()
    df[country_col_2] = df[country_col_2].astype(str).str.strip()
    df["weight"] = pd.to_numeric(df["weight"], errors="coerce")
    assert df["weight"].notna().all() and (df["weight"] > 0).all(), "Weights must be positive"

    from_1 = df.groupby(["year", "city_1", country_col_1])["weight"].sum().reset_index(name="strength")
    from_1 = from_1.rename(columns={"city_1": "city", country_col_1: "country"})
    from_2 = df.groupby(["year", "city_2", country_col_2])["weight"].sum().reset_index(name="strength")
    from_2 = from_2.rename(columns={"city_2": "city", country_col_2: "country"})
    all_str = pd.concat([from_1, from_2], ignore_index=True)
    total_strength = all_str.groupby(["year", "city", "country"])["strength"].sum().reset_index()

    sum_strength = total_strength["strength"].sum()
    sum_weight = df["weight"].sum()
    assert abs(sum_strength - 2 * sum_weight) < 1e-9, (
        f"Sum of strengths ({sum_strength}) should equal 2 * sum(weight) ({2 * sum_weight})"
    )
