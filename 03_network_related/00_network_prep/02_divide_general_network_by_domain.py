"""
@Author  : Jan Meyerhoff-Liang
@File    : 02_divide_general_network_by_domain.py
@Time    : 05/02/2026 13:15
@Desc    : CLI entry for prep step 2 only (domain split, CPC + IPC).

Step 2 only: split the all-inventors CSV by domain (see network_utils.network_domain_split).

This is the single script for domain splitting; centrality folders no longer ship a duplicate.

Requires step 1 output (network_utils.network_paths.ALL_INVENTORS_NETWORK_CSV). If it is missing,
run:
  python3 03_network_related/00_network_prep/run_network_prep.py --step 1

For steps 1–2, or 1–4 together:
  python3 03_network_related/00_network_prep/run_network_prep.py
  python3 03_network_related/00_network_prep/run_network_prep.py --step full
After step 2, shared inventor/city graphs: --step graphs or scripts 03 / 04 in this folder.
"""

from __future__ import annotations

import sys
from pathlib import Path

_NETWORK_RELATED = Path(__file__).resolve().parents[1]
if str(_NETWORK_RELATED) not in sys.path:
    sys.path.insert(0, str(_NETWORK_RELATED))

from network_utils.network_domain_split import main

if __name__ == "__main__":
    main()
