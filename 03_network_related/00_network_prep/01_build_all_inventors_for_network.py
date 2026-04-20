"""
@Author  : Jan Meyerhoff-Liang
@File    : 01_build_all_inventors_for_network.py
@Time    : 04/02/2026 06:40
@Desc    : CLI entry for prep step 1 only (all-inventors table).

Step 1 only: build the all-inventors network CSV (implementation: network_utils.network_all_inventors_export).

Full pipeline (step 1 then step 2):
  python3 03_network_related/00_network_prep/run_network_prep.py
"""

from __future__ import annotations

import sys
from pathlib import Path

_NETWORK_RELATED = Path(__file__).resolve().parents[1]
if str(_NETWORK_RELATED) not in sys.path:
    sys.path.insert(0, str(_NETWORK_RELATED))

from network_utils.network_all_inventors_export import main

if __name__ == "__main__":
    main()
