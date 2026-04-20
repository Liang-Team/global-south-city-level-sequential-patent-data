"""
@Author  : Jan Meyerhoff-Liang
@File    : 03_build_inventor_networks_by_domain.py
@Time    : 06/02/2026 11:22
@Desc    : CLI entry for prep step 3 (shared inventor collaboration networks per domain).

Step 3 (shared): inventor–inventor collaboration networks per domain.

Run once after step 2. Same outputs for degree, betweenness, and PageRank.
"""

from __future__ import annotations

import sys
from pathlib import Path

_NETWORK_RELATED = Path(__file__).resolve().parents[1]
if str(_NETWORK_RELATED) not in sys.path:
    sys.path.insert(0, str(_NETWORK_RELATED))

from network_utils.inventor_network_by_domain import main

if __name__ == "__main__":
    main()
