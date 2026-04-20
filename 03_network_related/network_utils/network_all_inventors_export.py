"""
@Author  : Jan Meyerhoff-Liang
@File    : network_all_inventors_export.py
@Time    : 07/02/2026 09:27
@Desc    : Prep step 1 — build all-inventors CSV for patents with any Global South inventor.

Prep step 1: build the all-inventors table for network analysis.

For every patent that has at least one Global South inventor, keep every inventor row
(Global South and collaborators) from the full geoc_inv_person extract, then apply the
same cleaning as in 01_select_those_in_global_south.ipynb.

Output: network_utils.network_paths.ALL_INVENTORS_NETWORK_CSV

Normally run via 00_network_prep/run_network_prep.py (step 1, or step 1+2 together).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

from .network_country_utils import find_project_root
from .network_paths import ALL_INVENTORS_NETWORK_CSV

_REPO = find_project_root(Path(__file__).resolve().parent)
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

_DATA_CLEANING = _REPO / "01_general_global_south" / "00_data_cleaning"
if str(_DATA_CLEANING) not in sys.path:
    sys.path.insert(0, str(_DATA_CLEANING))

from scripts.path_config import (  # noqa: E402
    DATA_SOURCES_ROOT,
    FILTERING_AND_CLEANING_ROOT,
)
from data_cleaning_utils import clean_data  # noqa: E402  # pyright: ignore[reportMissingImports]

GLOBAL_SOUTH_CSV = FILTERING_AND_CLEANING_ROOT / "general" / "geoc_inv_person_global_south.csv"
FULL_INVENTOR_FILE = DATA_SOURCES_ROOT / "geoc_inv_person.txt"
OUTPUT_CSV = ALL_INVENTORS_NETWORK_CSV
OUTPUT_DIR = OUTPUT_CSV.parent

CHUNK_SIZE = 1_000_000


def main() -> None:
    if not GLOBAL_SOUTH_CSV.exists():
        raise FileNotFoundError(f"Global South file not found: {GLOBAL_SOUTH_CSV}")
    if not FULL_INVENTOR_FILE.exists():
        raise FileNotFoundError(f"Full inventor file not found: {FULL_INVENTOR_FILE}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading Global South inventor data to get patent IDs...")
    gs = pd.read_csv(GLOBAL_SOUTH_CSV, usecols=["appln_id"])
    target_appln_ids = set(
        pd.to_numeric(gs["appln_id"], errors="coerce").dropna().astype("int64")
    )
    del gs
    print(f"  Number of patents with at least one Global South inventor: {len(target_appln_ids):,}")

    print("Reading full inventor data in chunks and keeping rows for those patents...")
    chunks = []
    for i, chunk in enumerate(
        pd.read_csv(
            FULL_INVENTOR_FILE,
            delimiter=",",
            encoding="utf-8",
            on_bad_lines="skip",
            low_memory=False,
            chunksize=CHUNK_SIZE,
        )
    ):
        appln = pd.to_numeric(chunk["appln_id"], errors="coerce")
        mask = appln.notna() & appln.astype("int64").isin(target_appln_ids)
        chunk = chunk.loc[mask]
        if len(chunk) > 0:
            chunks.append(chunk)
        if (i + 1) % 10 == 0:
            print(f"  Processed {(i + 1) * CHUNK_SIZE:,} rows...")

    out = pd.concat(chunks, ignore_index=True)
    print(f"Total rows (all inventors for Global South patents): {len(out):,}")

    print("\n" + "=" * 80)
    print("Applying data cleaning...")
    print("=" * 80)
    out = clean_data(out)
    print("Data cleaning completed!")

    if "city_id" not in out.columns:
        raise ValueError(
            "ERROR: 'city_id' column is missing from the dataset. "
            "Please check that clean_data adds city_id or that the source data contains it."
        )

    print(f"\nSaving cleaned data to {OUTPUT_CSV}...")
    out.to_csv(OUTPUT_CSV, index=False, encoding="utf-8")
    print(f"Done. Output: {OUTPUT_CSV}")
    print(f"Output file size: {OUTPUT_CSV.stat().st_size / (1024**2):.2f} MB")


if __name__ == "__main__":
    main()
