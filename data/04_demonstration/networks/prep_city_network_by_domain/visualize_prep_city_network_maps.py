#!/usr/bin/env python3
"""
@Author  : Jan Meyerhoff-Liang
@File    : visualize_prep_city_network_maps.py
@Time    : 17/04/2026 12:07
@Desc    : Optional 5-year city collaboration PNG maps from prep by_5year CSVs (demo only).

Run after 03_network_related/00_network_prep/04_build_city_networks_by_domain.py has written
city_network_* CSVs under data/01_intermediate/.../network/domain/<domain>/by_5year/.

Reads those CSVs; writes PNGs to this directory (per-domain subfolders), same layout as
network_utils.network_paths.PREP_CITY_NETWORK_MAPS_DIR.
"""

from __future__ import annotations

import argparse
import re
import sys
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import networkx as nx
import pandas as pd
import seaborn as sns

warnings.filterwarnings("ignore")

# Project root: parent walk until 03_network_related exists
_HERE = Path(__file__).resolve()
for _ROOT in [_HERE, *_HERE.parents]:
    if (_ROOT / "03_network_related" / "network_utils").is_dir():
        break
else:
    raise RuntimeError(
        "Could not find project root (expected a parent of this file to contain 03_network_related/)."
    )

if str(_ROOT / "03_network_related") not in sys.path:
    sys.path.insert(0, str(_ROOT / "03_network_related"))

from network_utils.domain_definitions import DOMAIN_ORDER  # noqa: E402
from network_utils.network_paths import (  # noqa: E402
    DOMAIN_NETWORK_OUTPUT_DIR,
    PREP_CITY_NETWORK_MAPS_DIR,
)

# Global South list (BISA) — same as network_utils.city_network_by_domain
_global_south_dir = _ROOT / "01_general_global_south" / "00_data_cleaning"
if str(_global_south_dir) not in sys.path:
    sys.path.insert(0, str(_global_south_dir))
from global_south_countries import GLOBAL_SOUTH_COUNTRY_NAMES  # noqa: E402

DOMAIN_BASE = DOMAIN_NETWORK_OUTPUT_DIR

sns.set_style("white")
plt.rcParams["figure.figsize"] = (16, 12)
plt.rcParams["font.size"] = 10
plt.rcParams["axes.labelsize"] = 12
plt.rcParams["axes.titlesize"] = 14
plt.rcParams["xtick.labelsize"] = 10
plt.rcParams["ytick.labelsize"] = 10
plt.rcParams["legend.fontsize"] = 10


def create_network_graph(
    nodes_df: pd.DataFrame,
    edges_df: pd.DataFrame,
    max_nodes: int = 100,
    min_weight: int = 1,
) -> nx.Graph:
    """Create an undirected weighted graph for plotting (city, country_code, country_name) nodes."""
    edges_filtered = edges_df[edges_df["weight"] >= min_weight].copy()
    G = nx.Graph()

    for _, row in nodes_df.iterrows():
        city = str(row["city"])
        country_code = str(row.get("country_code", ""))
        country_name = str(row.get("country_name", ""))
        node_id = (city, country_code, country_name)
        G.add_node(
            node_id,
            city=city,
            country_code=country_code,
            country_name=country_name,
        )

    for _, row in edges_filtered.iterrows():
        node1 = (
            str(row["city_1"]),
            str(row.get("country_code_1", "")),
            str(row.get("country_name_1", "")),
        )
        node2 = (
            str(row["city_2"]),
            str(row.get("country_code_2", "")),
            str(row.get("country_name_2", "")),
        )
        weight = float(row["weight"])
        if node1 != node2:
            if G.has_edge(node1, node2):
                G[node1][node2]["weight"] += weight
            else:
                G.add_edge(node1, node2, weight=weight)

    if len(G.nodes()) > max_nodes:
        degrees = dict(G.degree())
        top_nodes = sorted(degrees.items(), key=lambda x: x[1], reverse=True)[:max_nodes]
        top_node_ids = [n for n, _ in top_nodes]
        G = G.subgraph(top_node_ids).copy()

    return G


def visualize_network(G: nx.Graph, period: str, category: str, output_path: Path) -> None:
    """Draw city network and save PNG (style aligned with general prep notebooks)."""
    if len(G.nodes()) == 0:
        print(f"    No nodes in network for {period}, skipping")
        return

    degrees = dict(G.degree())
    degree_values = list(degrees.values())
    min_size, max_size = 50, 800
    if degree_values:
        min_degree = min(degree_values)
        max_degree = max(degree_values)
        if max_degree > min_degree:
            node_sizes = [
                min_size
                + (max_size - min_size)
                * (degrees[node] - min_degree)
                / (max_degree - min_degree)
                for node in G.nodes()
            ]
        else:
            node_sizes = [min_size] * len(G.nodes())
    else:
        node_sizes = [min_size] * len(G.nodes())

    edge_weights = [G[u][v].get("weight", 1) for u, v in G.edges()]
    if edge_weights:
        min_w, max_w = min(edge_weights), max(edge_weights)
        if max_w > min_w:
            edge_widths = [
                0.5 + 3.0 * (w - min_w) / (max_w - min_w) for w in edge_weights
            ]
        else:
            edge_widths = [1.0] * len(edge_weights)
    else:
        edge_widths = [1.0] * len(G.edges())

    try:
        if len(G.nodes()) < 100:
            pos = nx.kamada_kawai_layout(G, weight="weight")
        else:
            pos = nx.spring_layout(
                G, k=1.5, iterations=50, weight="weight", seed=42
            )
    except Exception:
        pos = nx.spring_layout(G, k=1.5, iterations=50, seed=42)

    fig, ax = plt.subplots(figsize=(16, 12))
    nx.draw_networkx_edges(
        G, pos, width=edge_widths, alpha=0.3, edge_color="gray", ax=ax
    )

    node_colors = []
    node_edge_colors = []
    for node in G.nodes():
        country = G.nodes[node].get("country_name", "Unknown")
        try:
            country = str(country).strip()
        except Exception:
            country = "Unknown"
        if country in GLOBAL_SOUTH_COUNTRY_NAMES:
            node_colors.append("#FF6B35")
            node_edge_colors.append("#C44536")
        else:
            node_colors.append("#4A90E2")
            node_edge_colors.append("#2E5C8A")

    nx.draw_networkx_nodes(
        G,
        pos,
        node_size=node_sizes,
        node_color=node_colors,
        alpha=0.7,
        edgecolors=node_edge_colors,
        linewidths=1.5,
        ax=ax,
    )

    if len(G.nodes()) > 0:
        sorted_nodes = sorted(degrees.items(), key=lambda x: x[1], reverse=True)
        num_labels = max(10, int(len(G.nodes()) * 0.2))
        important_nodes = [node for node, _ in sorted_nodes[:num_labels]]
        labels = {
            node: (node[0][:18] if len(node[0]) > 18 else node[0])
            for node in important_nodes
        }
        nx.draw_networkx_labels(
            G,
            pos,
            labels=labels,
            font_size=8,
            font_weight="bold",
            ax=ax,
            bbox=dict(
                boxstyle="round,pad=0.3",
                facecolor="white",
                alpha=0.7,
                edgecolor="none",
            ),
        )

    category_title = category.replace("_", " ").title()
    ax.set_title(
        f"City Collaboration Network - {category_title}: {period}\n"
        f"Nodes: {len(G.nodes()):,} | Edges: {len(G.edges()):,}",
        fontsize=16,
        fontweight="bold",
        pad=20,
    )
    ax.axis("off")

    legend_elements = [
        mpatches.Patch(color="#FF6B35", alpha=0.7, label="Global South Cities"),
        mpatches.Patch(color="#4A90E2", alpha=0.7, label="Other Cities"),
        mpatches.Patch(
            color="gray", alpha=0.3, label="Collaboration (thickness = weight)"
        ),
    ]
    ax.legend(
        handles=legend_elements,
        loc="upper right",
        frameon=True,
        fancybox=True,
        shadow=True,
    )

    plt.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"    Saved: {output_path.name}")


def get_canonical_5year_periods(start_year: int, end_year: int) -> list[str]:
    periods: list[str] = []
    for start in range(start_year, end_year + 1, 5):
        end = min(start + 5 - 1, end_year)
        if end < start:
            continue
        periods.append(f"{start}-{end}")
    return periods


def infer_year_range_from_edges_dir(edges_dir: Path) -> tuple[int, int] | None:
    """Infer (start_year, end_year) from existing city_network_edges_<period>.csv filenames."""
    years: list[int] = []
    for f in edges_dir.glob("city_network_edges_*.csv"):
        m = re.search(r"city_network_edges_(\d{4})-(\d{4})\.csv$", f.name)
        if m:
            years.extend([int(m.group(1)), int(m.group(2))])
    if not years:
        return None
    return min(years), max(years)


def generate_maps_for_category(category: str, start_year: int | None, end_year: int | None) -> None:
    by_5year_dir = DOMAIN_BASE / category / "by_5year"
    edges_dir = by_5year_dir / "city_network_edges"
    nodes_dir = by_5year_dir / "city_network_nodes"

    if not edges_dir.exists():
        print(f"[Skip] No 5-year edges directory for {category}: {edges_dir}")
        return

    inferred = infer_year_range_from_edges_dir(edges_dir)
    if inferred is None:
        print(f"[Skip] No edge CSVs in {edges_dir}")
        return
    sy, ey = inferred
    if start_year is not None:
        sy = start_year
    if end_year is not None:
        ey = end_year

    periods = get_canonical_5year_periods(sy, ey)
    if not periods:
        print(f"[Skip] No 5-year periods in range {sy}-{ey} for {category}")
        return

    viz_dir = PREP_CITY_NETWORK_MAPS_DIR / category
    viz_dir.mkdir(parents=True, exist_ok=True)
    print(f"\n{category} — PNG output: {viz_dir}")

    for period in periods:
        edge_file = edges_dir / f"city_network_edges_{period}.csv"
        if not edge_file.exists():
            continue

        edges_df = pd.read_csv(edge_file, encoding="utf-8")
        if len(edges_df) == 0:
            continue

        nodes_file = nodes_dir / f"city_network_nodes_{period}.csv"
        if nodes_file.exists():
            nodes_df = pd.read_csv(nodes_file, encoding="utf-8")
        else:
            nodes_from_edges_1 = edges_df[
                ["city_1", "country_code_1", "country_name_1"]
            ].rename(
                columns={
                    "city_1": "city",
                    "country_code_1": "country_code",
                    "country_name_1": "country_name",
                }
            )
            nodes_from_edges_2 = edges_df[
                ["city_2", "country_code_2", "country_name_2"]
            ].rename(
                columns={
                    "city_2": "city",
                    "country_code_2": "country_code",
                    "country_name_2": "country_name",
                }
            )
            nodes_df = pd.concat([nodes_from_edges_1, nodes_from_edges_2], ignore_index=True)
            nodes_df = nodes_df.drop_duplicates(
                subset=["city", "country_code", "country_name"]
            ).reset_index(drop=True)

        G = create_network_graph(nodes_df, edges_df, max_nodes=100, min_weight=1)
        output_path = viz_dir / f"{category}_network_{period}.png"
        visualize_network(G, period, category, output_path)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build 5-year city collaboration map PNGs from prep by_5year CSVs."
    )
    parser.add_argument(
        "--domain",
        choices=[*DOMAIN_ORDER, "all"],
        default="all",
        help="Which technology domain to plot (default: all).",
    )
    parser.add_argument(
        "--start-year",
        type=int,
        default=None,
        help="Override window range start (default: infer from CSVs).",
    )
    parser.add_argument(
        "--end-year",
        type=int,
        default=None,
        help="Override window range end (default: infer from CSVs).",
    )
    args = parser.parse_args()

    print("=" * 70)
    print("Prep city network maps (demonstration PNGs)")
    print("=" * 70)
    print(f"Input:  {DOMAIN_BASE}/<domain>/by_5year/city_network_edges/")
    print(f"Output: {PREP_CITY_NETWORK_MAPS_DIR}/<domain>/*.png")

    categories = DOMAIN_ORDER if args.domain == "all" else [args.domain]
    for category in categories:
        generate_maps_for_category(category, args.start_year, args.end_year)

    print("\n" + "=" * 70)
    print("Done.")
    print("=" * 70)


if __name__ == "__main__":
    main()
