"""
@Author  : Jan Meyerhoff-Liang
@File    : city_network_by_domain.py
@Time    : 04/02/2026 10:44
@Desc    : City-level domain networks and annual / 3y / 5y CSV windows (shared prep).

City-level collaboration networks per domain plus time-window CSV splits only.

Metric-agnostic: same city networks feed degree, betweenness, and PageRank — run once.

Input:
  - network_paths.DOMAIN_NETWORK_OUTPUT_DIR/{category}/inventor_network_nodes_{category}.csv
  - .../inventor_network_edges_{category}.csv (from network_utils.inventor_network_by_domain)

Output paths use DOMAIN_BASE below (= DOMAIN_NETWORK_OUTPUT_DIR/<category>/).
  Full path layout is defined only in network_paths.py (data/.../domain/...).
  - city_network_nodes_*.csv, city_network_edges_*.csv
  - by_year/, by_3year/, by_5year/ (CSV splits only)

Optional 5-year PNG maps: run data/04_demonstration/networks/prep_city_network_by_domain/
visualize_prep_city_network_maps.py (see 00_network_prep/04_build_city_networks_by_domain.py).

Logic derives from 01_general notebooks (cross-city network, split by year).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .domain_definitions import DOMAIN_ORDER
from .network_paths import DOMAIN_NETWORK_OUTPUT_DIR

# All reads/writes under DOMAIN_NETWORK_OUTPUT_DIR (CPC ∪ IPC domain split; see network_paths).
DOMAIN_BASE = DOMAIN_NETWORK_OUTPUT_DIR


def order_city_pair(row):
    """
    Ensure canonical order for undirected edges using standardized keys.
    
    This ensures each city pair appears only once in the network.
    """
    a = (
        row["city_1"],
        str(row.get("country_code_1", "")),
        str(row.get("country_name_1", "")),
    )
    b = (
        row["city_2"],
        str(row.get("country_code_2", "")),
        str(row.get("country_name_2", "")),
    )
    if a <= b:
        return (
            row["city_1"],
            row["country_code_1"],
            row["country_name_1"],
            row["city_2"],
            row["country_code_2"],
            row["country_name_2"],
        )
    return (
        row["city_2"],
        row["country_code_2"],
        row["country_name_2"],
        row["city_1"],
        row["country_code_1"],
        row["country_name_1"],
    )


def build_city_network(nodes_df: pd.DataFrame, edges_df: pd.DataFrame, category: str) -> tuple:
    """
    Aggregate inventor-level network to city level.
    
    Args:
        nodes_df: DataFrame with columns [year, person_id, city, country_code, country_name]
        edges_df: DataFrame with columns [year, person_id_1, person_id_2, weight]
        category: domain name
        
    Returns:
        Tuple of (city_nodes_df, city_edges_df)
    """
    print(f"\nBuilding city network for {category}...")
    
    # Step 1: Attach city and standardized country identifiers to each end of every edge
    print("  Step 1: Attaching city/country_code/country_name to edges...")
    nodes_1 = nodes_df[["year", "person_id", "city", "country_code", "country_name"]].rename(
        columns={
            "person_id": "person_id_1",
            "city": "city_1",
            "country_code": "country_code_1",
            "country_name": "country_name_1",
        }
    )
    edges_with_cities = edges_df.merge(nodes_1, on=["year", "person_id_1"], how="left")
    
    nodes_2 = nodes_df[["year", "person_id", "city", "country_code", "country_name"]].rename(
        columns={
            "person_id": "person_id_2",
            "city": "city_2",
            "country_code": "country_code_2",
            "country_name": "country_name_2",
        }
    )
    edges_with_cities = edges_with_cities.merge(nodes_2, on=["year", "person_id_2"], how="left")
    
    # Drop rows where either city is missing
    edges_with_cities = edges_with_cities.dropna(subset=["city_1", "city_2"])
    edges_with_cities["city_1"] = edges_with_cities["city_1"].astype(str).str.strip()
    edges_with_cities["city_2"] = edges_with_cities["city_2"].astype(str).str.strip()
    edges_with_cities["country_code_1"] = edges_with_cities["country_code_1"].fillna("").astype(str).str.strip().str.upper()
    edges_with_cities["country_code_2"] = edges_with_cities["country_code_2"].fillna("").astype(str).str.strip().str.upper()
    edges_with_cities["country_name_1"] = edges_with_cities["country_name_1"].fillna("").astype(str).str.strip()
    edges_with_cities["country_name_2"] = edges_with_cities["country_name_2"].fillna("").astype(str).str.strip()
    
    # Exclude empty city or missing country identifiers on either side.
    bad = (
        (edges_with_cities["city_1"] == "")
        | (edges_with_cities["city_2"] == "")
        | (
            (edges_with_cities["country_code_1"] == "")
            & (edges_with_cities["country_name_1"] == "")
        )
        | (
            (edges_with_cities["country_code_2"] == "")
            & (edges_with_cities["country_name_2"] == "")
        )
    )
    edges_with_cities = edges_with_cities.loc[~bad]
    
    print(f"    Edges with valid city/country metadata: {len(edges_with_cities):,}")
    
    # Step 2: Aggregate to city-city edges per year
    print("  Step 2: Aggregating to city-city edges...")
    ordered = edges_with_cities.apply(order_city_pair, axis=1, result_type="expand")
    ordered.columns = [
        "city_1",
        "country_code_1",
        "country_name_1",
        "city_2",
        "country_code_2",
        "country_name_2",
    ]
    ordered["year"] = edges_with_cities["year"].values
    ordered["weight"] = edges_with_cities["weight"].values

    # Cross-city only: drop self-loops (within-city edges)
    key_1 = ordered["country_code_1"].replace("", pd.NA).fillna(ordered["country_name_1"])
    key_2 = ordered["country_code_2"].replace("", pd.NA).fillna(ordered["country_name_2"])
    self_loop = (ordered["city_1"] == ordered["city_2"]) & (key_1 == key_2)
    ordered = ordered.loc[~self_loop]

    # Sum weights by standardized city pair key.
    city_edges = (
        ordered.groupby(
            [
                "year",
                "city_1",
                "country_code_1",
                "country_name_1",
                "city_2",
                "country_code_2",
                "country_name_2",
            ],
            as_index=False,
        )["weight"]
        .sum()
    )
    
    print(f"    City-city edges (all years): {len(city_edges):,}")
    
    # Step 3: Build city nodes (one row per year and city)
    print("  Step 3: Building city nodes...")
    nodes_clean = nodes_df.dropna(subset=["city"])
    nodes_clean["city"] = nodes_clean["city"].astype(str).str.strip()
    nodes_clean["country_code"] = nodes_clean["country_code"].fillna("").astype(str).str.strip().str.upper()
    nodes_clean["country_name"] = nodes_clean["country_name"].fillna("").astype(str).str.strip()
    nodes_clean = nodes_clean[nodes_clean["city"] != ""]
    nodes_clean = nodes_clean[
        ~((nodes_clean["country_code"] == "") & (nodes_clean["country_name"] == ""))
    ]
    
    city_nodes = (
        nodes_clean[["year", "city", "country_code", "country_name"]]
        .drop_duplicates()
        .sort_values(["year", "city", "country_code", "country_name"])
        .reset_index(drop=True)
    )
    
    print(f"    City nodes (year-city-country metadata): {len(city_nodes):,}")
    
    return city_nodes, city_edges


def split_by_year(df: pd.DataFrame, output_dir: Path, file_prefix: str):
    """
    Split a DataFrame by year column (annual windows).
    
    Args:
        df: DataFrame with 'year' column
        output_dir: Directory to save split files
        file_prefix: Prefix for output filenames
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    
    years = sorted(df["year"].unique())
    for year in years:
        year_data = df[df["year"] == year].copy()
        output_file = output_dir / f"{file_prefix}_{year}.csv"
        year_data.to_csv(output_file, index=False, encoding="utf-8")
    
    print(f"    Saved {len(years)} annual files to {output_dir.name}/")


def aggregate_by_window(df: pd.DataFrame, window_size: int, start_year: int, end_year: int) -> pd.DataFrame:
    """
    Aggregate data by non-overlapping time windows (3-year or 5-year).
    
    For nodes: Keep unique nodes that appear in the window.
    For edges: Sum weights for edges across years in the window.
    
    Args:
        df: DataFrame with 'year' column
        window_size: Size of the window (3 or 5)
        start_year: Starting year
        end_year: Ending year
        
    Returns:
        DataFrame with aggregated data, adding 'period' column
    """
    aggregated_data = []
    
    # Non-overlapping windows: step by window_size
    for start in range(start_year, end_year + 1, window_size):
        end = min(start + window_size - 1, end_year)
        if end < start:
            continue
        
        # Filter data for this window
        window_data = df[df["year"].between(start, end)].copy()
        
        if len(window_data) == 0:
            continue
        
        # Determine if this is a nodes file or edges file
        if (
            "city" in df.columns
            and "country_code" in df.columns
            and "country_name" in df.columns
            and "city_1" not in df.columns
        ):
            # City nodes file: keep unique nodes
            window_data = window_data.sort_values("year", ascending=False)
            window_data = window_data.drop_duplicates(
                subset=["city", "country_code", "country_name"], keep="first"
            )
            if "year" in window_data.columns:
                window_data = window_data.drop(columns=["year"])
        elif "city_1" in df.columns:
            # City edges file: aggregate weights
            window_data = window_data.groupby(
                [
                    "city_1",
                    "country_code_1",
                    "country_name_1",
                    "city_2",
                    "country_code_2",
                    "country_name_2",
                ],
                as_index=False,
            )["weight"].sum()
            if "year" in window_data.columns:
                window_data = window_data.drop(columns=["year"])
        
        # Add period label
        window_data["period"] = f"{start}-{end}"
        aggregated_data.append(window_data)
    
    if not aggregated_data:
        return pd.DataFrame()
    
    result = pd.concat(aggregated_data, ignore_index=True)
    return result


def split_by_window(df: pd.DataFrame, output_dir: Path, file_prefix: str, window_size: int, year_range=None):
    """
    Split a DataFrame by non-overlapping time windows (3-year or 5-year).
    
    Args:
        df: DataFrame with 'year' column
        output_dir: Directory to save split files
        file_prefix: Prefix for output filenames
        window_size: Size of the window (3 or 5)
        year_range: Optional tuple (start_year, end_year) to use for window calculation.
                    If None, uses the year range from df.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    
    if year_range is None:
        years = sorted(df["year"].unique())
        start_year = int(years[0])
        end_year = int(years[-1])
    else:
        start_year, end_year = year_range
    
    # Aggregate by windows
    aggregated_df = aggregate_by_window(df, window_size, start_year, end_year)
    
    if len(aggregated_df) == 0:
        return
    
    # Split by period
    periods = sorted(aggregated_df["period"].unique())
    
    for period in periods:
        period_data = aggregated_df[aggregated_df["period"] == period].copy()
        
        if "year" in period_data.columns:
            period_data = period_data.drop(columns=["year"])
        
        output_file = output_dir / f"{file_prefix}_{period}.csv"
        period_data.to_csv(output_file, index=False, encoding="utf-8")
    
    print(f"    Saved {len(periods)} {window_size}-year window files to {output_dir.name}/")


def main():
    """Build city networks for all domains (CSV outputs and time windows only)."""
    
    print("=" * 70)
    print("Constructing City Networks by Domain")
    print("=" * 70)
    print(f"Base directory (domain data folder): {DOMAIN_BASE}")
    
    # Process each category
    for category in DOMAIN_ORDER:
        print(f"\n{'='*70}")
        print(f"Processing category: {category}")
        print(f"{'='*70}")
        
        # Input files
        nodes_input = DOMAIN_BASE / category / f"inventor_network_nodes_{category}.csv"
        edges_input = DOMAIN_BASE / category / f"inventor_network_edges_{category}.csv"
        
        if not nodes_input.exists() or not edges_input.exists():
            print(f"⚠️  WARNING: Input files not found for {category}")
            print(f"   Nodes: {nodes_input.exists()}")
            print(f"   Edges: {edges_input.exists()}")
            print(f"   Skipping {category}...")
            continue
        
        # Load inventor network data
        print(f"\nLoading inventor network data...")
        nodes_df = pd.read_csv(nodes_input, encoding="utf-8")
        edges_df = pd.read_csv(edges_input, encoding="utf-8")
        print(f"  Inventor nodes: {len(nodes_df):,} rows")
        print(f"  Inventor edges: {len(edges_df):,} rows")
        
        # Build city network
        city_nodes, city_edges = build_city_network(nodes_df, edges_df, category)
        
        # Save city network files
        output_dir = DOMAIN_BASE / category
        city_nodes_output = output_dir / f"city_network_nodes_{category}.csv"
        city_edges_output = output_dir / f"city_network_edges_{category}.csv"
        
        city_nodes.to_csv(city_nodes_output, index=False, encoding="utf-8")
        city_edges.to_csv(city_edges_output, index=False, encoding="utf-8")
        
        print(f"\n  ✓ Saved city network files:")
        print(f"    - {city_nodes_output.name}")
        print(f"    - {city_edges_output.name}")
        
        # Split by time windows
        print(f"\n  Splitting by time windows...")
        
        # Use union of year ranges (earliest start, latest end) to ensure consistent window boundaries
        # Windows start from the earliest data year, even if some windows have no edges
        nodes_years = sorted(city_nodes["year"].unique())
        edges_years = sorted(city_edges["year"].unique())
        union_start_year = min(int(nodes_years[0]), int(edges_years[0]))
        union_end_year = max(int(nodes_years[-1]), int(edges_years[-1]))
        union_year_range = (union_start_year, union_end_year)
        
        print(f"    Year range for windows: {union_start_year} to {union_end_year}")
        print(f"    Nodes years: {int(nodes_years[0])} to {int(nodes_years[-1])}")
        print(f"    Edges years: {int(edges_years[0])} to {int(edges_years[-1])}")
        
        # Annual (by_year)
        by_year_dir = output_dir / "by_year"
        split_by_year(city_nodes, by_year_dir / "city_network_nodes", "city_network_nodes")
        split_by_year(city_edges, by_year_dir / "city_network_edges", "city_network_edges")
        
        # 3-year windows (use union year range to ensure consistent window boundaries)
        by_3year_dir = output_dir / "by_3year"
        split_by_window(city_nodes, by_3year_dir / "city_network_nodes", "city_network_nodes", 3, union_year_range)
        split_by_window(city_edges, by_3year_dir / "city_network_edges", "city_network_edges", 3, union_year_range)
        
        # 5-year windows (use union year range to ensure consistent window boundaries)
        by_5year_dir = output_dir / "by_5year"
        split_by_window(city_nodes, by_5year_dir / "city_network_nodes", "city_network_nodes", 5, union_year_range)
        split_by_window(city_edges, by_5year_dir / "city_network_edges", "city_network_edges", 5, union_year_range)
    
    print("\n" + "=" * 70)
    print("✓ All city networks constructed (CSV time windows).")
    print("=" * 70)
    print("\nOutput structure:")
    print(f"  {DOMAIN_BASE}/")
    print(f"    └── {{category}}/")
    print(f"        ├── city_network_nodes_{{category}}.csv")
    print(f"        ├── city_network_edges_{{category}}.csv")
    print(f"        ├── by_year/")
    print(f"        ├── by_3year/")
    print(f"        └── by_5year/")


if __name__ == "__main__":
    main()
