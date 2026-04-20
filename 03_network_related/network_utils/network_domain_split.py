"""
@Author  : Jan Meyerhoff-Liang
@File    : network_domain_split.py
@Time    : 08/02/2026 10:38
@Desc    : Prep step 2 — domain-split inventor rows using CPC + IPC technology fields.

Prep step 2: split the Global South all-inventors network CSV into domain-specific files.

Steps (high level):
1) Collect unique appln_id values from the network table.
2) Build per-domain appln_id sets from cpc_all.txt (CPC prefix match).
3) Build per-domain appln_id sets from tech_all.txt (techn_field labels).
4) Take the union CPC | IPC per domain (same rule as 02_build_domain_subsets_with_cpc_ipc.py).
5) Stream the network CSV in chunks and append rows into one output file per domain.

Centrality notebooks (degree, betweenness, PageRank) read the shared outputs under
data/.../network/domain/<domain>/.

Typical invocation: 00_network_prep/run_network_prep.py (step 1 then step 2).
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Set

import pandas as pd

from .domain_definitions import CPC_PREFIXES, DOMAIN_ORDER, IPC_TECH_FIELDS
from .network_paths import (
    ALL_INVENTORS_NETWORK_CSV as NETWORK_CSV,
    CPC_ALL_TXT as CPC_FILE,
    DOMAIN_NETWORK_OUTPUT_DIR as OUTPUT_BASE,
    TECH_ALL_TXT as TECH_FILE,
)

CHUNK_SIZE = 500_000
CPC_CHUNK_SIZE = 2_000_000
TECH_CHUNK_SIZE = 2_000_000


def get_network_appln_ids(path: Path, chunk_size: int = CHUNK_SIZE) -> Set[int]:
    """Collect unique appln_id from the network export without loading the full file."""
    print("Reading unique appln_id from network data...")
    ids: Set[int] = set()
    for chunk in pd.read_csv(path, usecols=["appln_id"], chunksize=chunk_size):
        ids.update(
            pd.to_numeric(chunk["appln_id"], errors="coerce")
            .dropna()
            .astype("int64")
            .tolist()
        )
    print(f"  Found {len(ids):,} unique application IDs.")
    return ids


def build_cpc_domain_appln_sets(
    cpc_path: Path,
    target_appln_ids: Set[int],
    chunk_size: int = CPC_CHUNK_SIZE,
) -> Dict[str, Set[int]]:
    """
    Scan cpc_all.txt in chunks; for each domain, keep appln_id if any CPC row has a
    class symbol whose first three characters match that domain's CPC_PREFIXES.
    """
    print("Building CPC-based appln_id sets from cpc_all.txt...")
    category_sets: Dict[str, Set[int]] = {name: set() for name in DOMAIN_ORDER}

    for i, chunk in enumerate(
        pd.read_csv(
            cpc_path,
            delimiter=",",
            encoding="utf-8",
            on_bad_lines="skip",
            low_memory=False,
            chunksize=chunk_size,
            usecols=["appln_id", "cpc_class_symbol"],
        )
    ):
        appln = pd.to_numeric(chunk["appln_id"], errors="coerce")
        mask = appln.notna() & appln.astype("int64").isin(target_appln_ids)
        chunk = chunk.loc[mask].copy()
        if chunk.empty:
            if (i + 1) % 50 == 0:
                print(f"  CPC chunks processed: ~{(i + 1) * chunk_size:,} source rows...")
            continue

        chunk["cpc_prefix"] = chunk["cpc_class_symbol"].astype(str).str.strip().str[:3]
        for cat_name, prefixes in CPC_PREFIXES.items():
            in_cat = chunk["cpc_prefix"].isin(prefixes)
            category_sets[cat_name].update(
                chunk.loc[in_cat, "appln_id"].astype("int64").unique().tolist()
            )

        if (i + 1) % 50 == 0:
            print(f"  CPC chunks processed: ~{(i + 1) * chunk_size:,} source rows...")

    for name in DOMAIN_ORDER:
        print(f"  CPC {name}: {len(category_sets[name]):,} appln_id")
    return category_sets


def build_ipc_domain_appln_sets(
    tech_path: Path,
    target_appln_ids: Set[int],
    chunk_size: int = TECH_CHUNK_SIZE,
) -> Dict[str, Set[int]]:
    """
    Scan tech_all.txt in chunks; for each domain, keep appln_id when techn_field matches
    one of that domain's IPC_TECH_FIELDS labels (WIPO technology fields).
    """
    print("Building IPC (technology-field) appln_id sets from tech_all.txt...")
    out: Dict[str, Set[int]] = {name: set() for name in DOMAIN_ORDER}

    for i, chunk in enumerate(
        pd.read_csv(
            tech_path,
            usecols=["appln_id", "techn_field"],
            chunksize=chunk_size,
            low_memory=False,
        )
    ):
        chunk = chunk[chunk["appln_id"].isin(target_appln_ids)].copy()
        if chunk.empty:
            if (i + 1) % 5 == 0:
                print(f"  tech_all chunks processed: ~{(i + 1) * chunk_size:,} source rows...")
            continue

        chunk["techn_field"] = chunk["techn_field"].astype(str).str.strip()
        for domain, fields in IPC_TECH_FIELDS.items():
            ids = chunk.loc[chunk["techn_field"].isin(fields), "appln_id"]
            out[domain].update(
                pd.to_numeric(ids, errors="coerce").dropna().astype("int64").tolist()
            )

        if (i + 1) % 5 == 0:
            print(f"  tech_all chunks processed: ~{(i + 1) * chunk_size:,} source rows...")

    for name in DOMAIN_ORDER:
        print(f"  IPC {name}: {len(out[name]):,} appln_id")
    return out


def merge_cpc_and_ipc_sets(
    cpc_sets: Dict[str, Set[int]],
    ipc_sets: Dict[str, Set[int]],
) -> Dict[str, Set[int]]:
    """Final domain membership = CPC evidence ∪ IPC technology-field evidence (per domain)."""
    merged = {d: cpc_sets[d] | ipc_sets[d] for d in DOMAIN_ORDER}
    print("\nUnion sets (CPC ∪ IPC) per domain:")
    for name in DOMAIN_ORDER:
        print(f"  {name}: {len(merged[name]):,} appln_id")
    return merged


def write_network_by_domain(
    network_path: Path,
    domain_appln_sets: Dict[str, Set[int]],
    output_base: Path,
    chunk_size: int = CHUNK_SIZE,
) -> None:
    """
    Stream the full network CSV and write rows to domain-specific outputs.
    The same row may appear in multiple domain files when appln_id is multi-domain.
    """
    print("\nWriting network rows by domain...")
    for name in DOMAIN_ORDER:
        (output_base / name).mkdir(parents=True, exist_ok=True)

    appln_by_domain = {name: set(map(int, domain_appln_sets[name])) for name in DOMAIN_ORDER}
    first_write = {name: True for name in DOMAIN_ORDER}

    for i, chunk in enumerate(
        pd.read_csv(
            network_path,
            delimiter=",",
            encoding="utf-8",
            low_memory=False,
            chunksize=chunk_size,
        )
    ):
        chunk_appln = pd.to_numeric(chunk["appln_id"], errors="coerce")
        for cat_name, ids in appln_by_domain.items():
            mask = chunk_appln.notna() & chunk_appln.astype("int64").isin(ids)
            sub = chunk.loc[mask]
            if sub.empty:
                continue
            out_path = (
                output_base
                / cat_name
                / f"geoc_inv_person_global_south_patents_all_inventors_{cat_name}.csv"
            )
            sub.to_csv(
                out_path,
                index=False,
                encoding="utf-8",
                mode="w" if first_write[cat_name] else "a",
                header=first_write[cat_name],
            )
            first_write[cat_name] = False
        if (i + 1) % 5 == 0:
            print(f"  Network chunks processed: {(i + 1) * chunk_size:,} rows...")

    print("\nOutput files:")
    for cat_name in DOMAIN_ORDER:
        out_path = (
            output_base
            / cat_name
            / f"geoc_inv_person_global_south_patents_all_inventors_{cat_name}.csv"
        )
        if out_path.exists():
            with open(out_path, "r", encoding="utf-8") as fh:
                n = sum(1 for _ in fh) - 1
            size_mb = out_path.stat().st_size / (1024**2)
            print(f"  {cat_name}: {out_path} ({n:,} rows, {size_mb:.2f} MB)")


def main() -> None:
    if not NETWORK_CSV.exists():
        raise FileNotFoundError(
            f"Network file not found: {NETWORK_CSV}\n\n"
            "Run step 1 first (build all-inventors CSV), then step 2. Recommended:\n"
            "  python3 03_network_related/00_network_prep/run_network_prep.py\n"
            "Or step 1 only:\n"
            "  python3 03_network_related/00_network_prep/run_network_prep.py --step 1"
        )
    if not CPC_FILE.exists():
        raise FileNotFoundError(f"CPC file not found: {CPC_FILE}")
    if not TECH_FILE.exists():
        raise FileNotFoundError(f"Technology table not found: {TECH_FILE}")

    OUTPUT_BASE.mkdir(parents=True, exist_ok=True)

    target_appln_ids = get_network_appln_ids(NETWORK_CSV)
    cpc_sets = build_cpc_domain_appln_sets(CPC_FILE, target_appln_ids)
    ipc_sets = build_ipc_domain_appln_sets(TECH_FILE, target_appln_ids)
    domain_sets = merge_cpc_and_ipc_sets(cpc_sets, ipc_sets)
    write_network_by_domain(NETWORK_CSV, domain_sets, OUTPUT_BASE)
    print("\nDone. Shared domain CSVs are ready for all centrality pipelines.")


if __name__ == "__main__":
    main()
