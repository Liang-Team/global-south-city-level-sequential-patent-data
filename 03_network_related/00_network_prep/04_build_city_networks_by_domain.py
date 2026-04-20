"""
@Author  : Jan Meyerhoff-Liang
@File    : 04_build_city_networks_by_domain.py
@Time    : 08/02/2026 14:48
@Desc    : CLI entry for prep step 4 (shared city networks and CSV time windows).

Step 4 (shared): city-level networks and annual / 3y / 5y CSV splits per domain.

Optional 5-year map PNGs: after this step, run visualize_prep_city_network_maps.py in
data/04_demonstration/networks/prep_city_network_by_domain/ (see printed paths below).

Requires step 3 outputs. Run once for all centrality metrics.
"""

from __future__ import annotations

import sys
from pathlib import Path

_NETWORK_RELATED = Path(__file__).resolve().parents[1]
if str(_NETWORK_RELATED) not in sys.path:
    sys.path.insert(0, str(_NETWORK_RELATED))

from network_utils.city_network_by_domain import main as build_city_networks
from network_utils.network_paths import (
    PREP_CITY_NETWORK_MAPS_DIR,
    PREP_CITY_NETWORK_MAPS_SCRIPT,
)

if __name__ == "__main__":
    build_city_networks()
    print()
    print("-" * 70)
    print("Optional — 5-year city collaboration map PNGs (demonstration; same folder as the script):")
    print(f"  Run:    python3 {PREP_CITY_NETWORK_MAPS_SCRIPT}")
    print(f"  View:   PNGs under {PREP_CITY_NETWORK_MAPS_DIR}/<domain>/")
    print("-" * 70)
