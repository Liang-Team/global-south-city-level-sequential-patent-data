"""
@Author  : Jan Meyerhoff-Liang
@File    : inventor_network_by_domain.py
@Time    : 06/02/2026 11:05
@Desc    : Weighted inventor collaboration graphs per domain (shared across centrality metrics).

Build weighted inventor–inventor collaboration networks per domain (metric-agnostic).

Reads domain-split inventor–patent rows from network_paths.DOMAIN_NETWORK_OUTPUT_DIR and
writes inventor_network_nodes_{domain}.csv and inventor_network_edges_{domain}.csv there.

Same graph is used for degree, betweenness, and PageRank pipelines — run this once.
"""

from __future__ import annotations

from itertools import combinations
from pathlib import Path

import pandas as pd

from .domain_definitions import DOMAIN_ORDER
from .network_paths import DOMAIN_NETWORK_OUTPUT_DIR

DOMAIN_DATA_DIR = DOMAIN_NETWORK_OUTPUT_DIR


def mode_or_empty(ser):
    """
    Return the most frequent non-null, non-empty value; if none, return empty string.
    If there is a frequency tie, return the value that appears first in the
    original yearly record order.

    Used to assign city/country fields to inventors when they have multiple values.
    """
    s = ser.dropna().astype(str).str.strip()
    s = s[(s != "") & (s != "nan")]
    if len(s) == 0:
        return ""
    counts = s.value_counts()
    max_count = counts.iloc[0]
    tied_values = set(counts[counts == max_count].index)
    for value in s:
        if value in tied_values:
            return value
    return ""


def build_edges_for_year(df_year: pd.DataFrame) -> pd.DataFrame:
    """
    Build weighted edges for one year: (person_id_1, person_id_2) -> count of co-invented patents.

    For each patent (appln_id), find all pairs of inventors who co-invented it.
    The edge weight is the number of patents that pair co-invented in that year.
    Edges are stored as undirected: person_id_1 < person_id_2.
    """
    patent_inventors = df_year.groupby("appln_id")["person_id"].apply(
        lambda x: list(x.dropna().unique())
    ).reset_index()

    edge_counts = []
    for _, row in patent_inventors.iterrows():
        persons = row["person_id"]
        if len(persons) < 2:
            continue

        for i, j in combinations(sorted(persons), 2):
            edge_counts.append((int(i), int(j)))

    if not edge_counts:
        return pd.DataFrame(columns=["person_id_1", "person_id_2", "weight"])

    edges = pd.DataFrame(edge_counts, columns=["person_id_1", "person_id_2"])
    edges = edges.groupby(["person_id_1", "person_id_2"], as_index=False).size().rename(
        columns={"size": "weight"}
    )
    return edges


def build_inventor_network(input_csv: Path, category: str) -> tuple:
    """Build inventor network (nodes and edges) for one domain."""
    print(f"\nProcessing {category}...")
    print(f"  Loading data from: {input_csv.name}")

    use_cols = ["appln_id", "person_id", "filing_date", "city", "country_name", "country_code"]
    df = pd.read_csv(input_csv, usecols=use_cols, encoding="utf-8", low_memory=False)

    df["filing_date"] = pd.to_datetime(df["filing_date"], errors="coerce")
    df["year"] = df["filing_date"].dt.year
    df = df.dropna(subset=["year"])
    df["year"] = df["year"].astype(int)

    df["country_name"] = (
        df["country_name"]
        .fillna("")
        .astype(str)
        .str.strip()
    )
    df["country_code"] = (
        df["country_code"]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.upper()
    )
    df["city"] = df["city"].fillna("").astype(str).str.strip()
    missing_name = df["country_name"] == ""
    df.loc[missing_name, "country_name"] = df.loc[missing_name, "country_code"]
    df = df[["appln_id", "person_id", "year", "city", "country_code", "country_name"]]

    print(f"  Loaded {len(df):,} inventor–patent rows")
    years = sorted(df["year"].unique())
    print(f"  Years: {years[0]} to {years[-1]} ({len(years)} years)")

    print("  Building edges...")
    all_edges = []
    for y in years:
        df_y = df[df["year"] == y]
        edges_y = build_edges_for_year(df_y)
        if len(edges_y) > 0:
            edges_y.insert(0, "year", y)
            all_edges.append(edges_y)
        if (y - years[0]) % 5 == 0 or y == years[-1]:
            print(f"    Year {y}: {len(edges_y):,} edges")

    edges_df = pd.concat(all_edges, ignore_index=True) if all_edges else pd.DataFrame(
        columns=["year", "person_id_1", "person_id_2", "weight"]
    )
    print(f"  Total edges (all years): {len(edges_df):,}")

    print("  Building nodes...")
    nodes_list = []
    for y in years:
        df_y = df[df["year"] == y]
        agg = df_y.groupby("person_id").agg(
            city=("city", mode_or_empty),
            country_code=("country_code", mode_or_empty),
            country_name=("country_name", mode_or_empty),
        ).reset_index()
        agg["year"] = y
        agg["city"] = agg["city"].fillna("").astype(str)
        agg["country_code"] = agg["country_code"].fillna("").astype(str).str.upper()
        agg["country_name"] = agg["country_name"].fillna("").astype(str)
        nodes_list.append(agg)

    nodes_df = pd.concat(nodes_list, ignore_index=True)
    nodes_df = nodes_df[["year", "person_id", "city", "country_code", "country_name"]]
    print(f"  Total nodes (all years): {len(nodes_df):,}")

    return nodes_df, edges_df


def main() -> None:
    print("=" * 70)
    print("Constructing Inventor Networks by Domain (shared; run once)")
    print("=" * 70)
    print(f"Base directory (domain data folder): {DOMAIN_DATA_DIR}")

    for category in DOMAIN_ORDER:
        input_csv = DOMAIN_DATA_DIR / category / f"geoc_inv_person_global_south_patents_all_inventors_{category}.csv"

        if not input_csv.exists():
            print(f"\nWARNING: Input file not found: {input_csv}")
            print(f"   Skipping {category}...")
            continue

        nodes_df, edges_df = build_inventor_network(input_csv, category)

        output_dir = DOMAIN_DATA_DIR / category
        output_dir.mkdir(parents=True, exist_ok=True)

        nodes_output = output_dir / f"inventor_network_nodes_{category}.csv"
        edges_output = output_dir / f"inventor_network_edges_{category}.csv"

        nodes_df.to_csv(nodes_output, index=False, encoding="utf-8")
        edges_df.to_csv(edges_output, index=False, encoding="utf-8")

        n_size = nodes_output.stat().st_size / (1024**2)
        e_size = edges_output.stat().st_size / (1024**2)

        print(f"  Saved nodes: {nodes_output.name} ({n_size:.2f} MB)")
        print(f"  Saved edges: {edges_output.name} ({e_size:.2f} MB)")

    print("\n" + "=" * 70)
    print("All inventor networks constructed successfully!")
    print("=" * 70)
    print(
        "\nNext: 00_network_prep/04_build_city_networks_by_domain.py "
        "(network_utils.city_network_by_domain)."
    )


if __name__ == "__main__":
    main()
