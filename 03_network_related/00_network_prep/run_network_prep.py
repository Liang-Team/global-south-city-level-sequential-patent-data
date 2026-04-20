#!/usr/bin/env python3
"""
@Author  : Jan Meyerhoff-Liang
@File    : run_network_prep.py
@Time    : 09/02/2026 16:42
@Desc    : Orchestrate network prep steps 1–4 (tables and shared domain graphs).

Run the shared network prep pipeline in order.

Step 1 — All-inventors CSV (patents with ≥1 Global South inventor, all co-inventors).
Step 2 — Domain-split inventor–patent tables (CPC + IPC technology fields).
Step 3 — Inventor collaboration networks per domain (shared across centrality metrics).
Step 4 — City networks and CSV time windows (shared). Optional PNG maps: run
  data/04_demonstration/networks/prep_city_network_by_domain/visualize_prep_city_network_maps.py
  after step 4 (see 04_build_city_networks_by_domain.py footer).

Usage:
  python3 03_network_related/00_network_prep/run_network_prep.py
      # default --step all: steps 1–2 only (tables)

  python3 03_network_related/00_network_prep/run_network_prep.py --step full
      # steps 1–4 (tables + graphs; long run)

  python3 03_network_related/00_network_prep/run_network_prep.py --step graphs
      # steps 3–4 only (requires step 2 outputs present)

  python3 03_network_related/00_network_prep/run_network_prep.py --step 1
      # or --step 2, 3, 4 for a single step
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_NETWORK_RELATED = Path(__file__).resolve().parents[1]
if str(_NETWORK_RELATED) not in sys.path:
    sys.path.insert(0, str(_NETWORK_RELATED))

from network_utils.city_network_by_domain import main as run_step_city_networks
from network_utils.inventor_network_by_domain import main as run_step_inventor_networks
from network_utils.network_all_inventors_export import main as run_step_all_inventors
from network_utils.network_domain_split import main as run_step_domain_split
from network_utils.network_paths import (
    PREP_CITY_NETWORK_MAPS_DIR,
    PREP_CITY_NETWORK_MAPS_SCRIPT,
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Network prep: domain tables (1–2) and shared domain graphs (3–4). "
            "Centrality-specific steps start after step 4."
        )
    )
    parser.add_argument(
        "--step",
        choices=("1", "2", "3", "4", "all", "graphs", "full"),
        default="all",
        help=(
            "1–4 = single step; all = 1+2 (default); graphs = 3+4; full = 1+2+3+4."
        ),
    )
    args = parser.parse_args()

    run_1 = args.step in ("1", "all", "full")
    run_2 = args.step in ("2", "all", "full")
    run_3 = args.step in ("3", "graphs", "full")
    run_4 = args.step in ("4", "graphs", "full")

    if run_1:
        print("=== Network prep step 1: all-inventors table ===\n")
        run_step_all_inventors()
    if run_2:
        print("\n=== Network prep step 2: domain split (CPC + IPC) ===\n")
        run_step_domain_split()
    if run_3:
        print("\n=== Network prep step 3: inventor networks by domain (shared) ===\n")
        run_step_inventor_networks()
    if run_4:
        print("\n=== Network prep step 4: city networks by domain (shared) ===\n")
        run_step_city_networks()
        print()
        print("-" * 70)
        print("Optional — 5-year city collaboration map PNGs (demonstration):")
        print(f"  Run:    python3 {PREP_CITY_NETWORK_MAPS_SCRIPT}")
        print(f"  View:   PNGs under {PREP_CITY_NETWORK_MAPS_DIR}/<domain>/")
        print("-" * 70)


if __name__ == "__main__":
    main()
