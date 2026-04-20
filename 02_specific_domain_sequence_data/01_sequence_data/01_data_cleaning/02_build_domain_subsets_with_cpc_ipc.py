"""
Build domain-tagged datasets using CPC + IPC.

This script creates a clean and explicit domain-tagging step for:
1) computing
2) environmental_technology
3) medicine

How domain tagging works:
- First, we reuse CPC codes already linked in
  `geoc_inv_person_global_south_with_cpc.csv` (from the previous linking notebook).
- Then, we add IPC-linked technology fields (`tech_all.txt` from the data source).
- Final domain membership is the union of CPC and IPC evidence.

What this script outputs:
1) A tagged general file with `domain_tags` and `domain_source_tags`.
2) Three domain-level cleaned files (one per domain).
3) A country-level coverage summary table (CPC-only vs CPC+IPC).

Naming convention:
All output files in this script end with `_cpc_plus_ipc.csv` to avoid ambiguity.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterable, Set

import argparse
import pandas as pd
import sys


# -----------------------------
# Project paths
# -----------------------------
BASE = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(BASE))
from scripts.path_config import (
    DATA_SOURCES_ROOT,
    FILTERING_AND_CLEANING_ROOT,
    QUALITY_CHECKS_ROOT,
)

DATA_SOURCES = DATA_SOURCES_ROOT
OUTPUT_ROOT = FILTERING_AND_CLEANING_ROOT
GENERAL_OUTPUT = OUTPUT_ROOT / "general"

GLOBAL_SOUTH_FILE = GENERAL_OUTPUT / "geoc_inv_person_global_south.csv"
TECH_FILE = DATA_SOURCES / "tech_all.txt"
CPC_LINKED_FILE = GENERAL_OUTPUT / "geoc_inv_person_global_south_with_cpc.csv"

SUMMARY_OUTPUT = QUALITY_CHECKS_ROOT / "general" / "coverage_domain_sources.csv"

TAGGED_OUTPUT = GENERAL_OUTPUT / "geoc_inv_person_global_south_with_domain_tags_cpc_plus_ipc.csv"
COMPUTING_OUTPUT = (
    OUTPUT_ROOT
    / "domain"
    / "computing"
    / "cleaned_domain_data_computing_global_south_cpc_plus_ipc.csv"
)
ENV_OUTPUT = (
    OUTPUT_ROOT
    / "domain"
    / "environmental_technology"
    / "cleaned_domain_data_environmental_technology_global_south_cpc_plus_ipc.csv"
)
MED_OUTPUT = (
    OUTPUT_ROOT
    / "domain"
    / "medicine"
    / "cleaned_domain_data_medicine_global_south_cpc_plus_ipc.csv"
)


# -----------------------------
# Domain definitions
# -----------------------------
# Keep original CPC definitions used in the project.
CPC_PREFIXES: Dict[str, Set[str]] = {
    "computing": {"G06", "G08", "G11", "G16"},
    "environmental_technology": {"Y02", "Y04"},
    "medicine": {"A61"},
}

# IPC-linked technology-field labels from tech_all.txt.
# This mapping is intentionally conservative (high precision over over-inclusion).
IPC_FIELDS: Dict[str, Set[str]] = {
    "computing": {
        "Computer technology",
        "Digital communication",
        "Telecommunications",
        "Basic communication processes",
        "IT methods for management",
    },
    "environmental_technology": {
        "Environmental technology",
    },
    "medicine": {
        "Medical technology",
        "Pharmaceuticals",
        "Biotechnology",
    },
}


def _ensure_inputs_exist() -> None:
    missing = [p for p in [GLOBAL_SOUTH_FILE, CPC_LINKED_FILE, TECH_FILE] if not p.exists()]
    if missing:
        missing_text = "\n".join(str(p) for p in missing)
        raise FileNotFoundError(f"Required input files not found:\n{missing_text}")


def _extract_cpc_prefixes(text: str) -> Set[str]:
    if not isinstance(text, str) or not text.strip():
        return set()
    prefixes = set()
    for code in text.split(","):
        code = code.strip()
        if len(code) >= 3:
            prefixes.add(code[:3])
    return prefixes


def _build_appln_sets_from_cpc_linked_file(
    cpc_linked_path: Path,
    target_appln_ids: Set[int],
    chunksize: int = 2_000_000,
    max_chunks: int | None = None,
) -> Dict[str, Set[int]]:
    """
    Build per-domain appln_id sets from already-linked CPC code strings.

    Input source:
    geoc_inv_person_global_south_with_cpc.csv
    (column: all_cpc_codes)
    """
    out = {k: set() for k in CPC_PREFIXES}
    usecols = ["appln_id", "all_cpc_codes"]

    for i, chunk in enumerate(
        pd.read_csv(cpc_linked_path, usecols=usecols, chunksize=chunksize, low_memory=False)
    ):
        if max_chunks is not None and i >= max_chunks:
            break
        chunk = chunk[chunk["appln_id"].isin(target_appln_ids)].copy()
        if chunk.empty:
            continue

        # Drop duplicated appln_id rows to avoid repeated parsing work.
        appln_codes = (
            chunk.groupby("appln_id", as_index=False)["all_cpc_codes"]
            .agg(lambda s: ", ".join(v for v in s.astype(str) if v and v != "nan"))
        )

        for row in appln_codes.itertuples(index=False):
            appln_id = int(row.appln_id)
            prefixes = _extract_cpc_prefixes(row.all_cpc_codes)
            if not prefixes:
                continue
            for domain, domain_prefixes in CPC_PREFIXES.items():
                if prefixes.intersection(domain_prefixes):
                    out[domain].add(appln_id)

        if (i + 1) % 5 == 0:
            print(f"  CPC-linked chunks processed: {(i + 1) * chunksize:,} rows")

    return out


def _build_appln_sets_from_ipc_fields(
    tech_path: Path,
    target_appln_ids: Set[int],
    chunksize: int = 2_000_000,
    max_chunks: int | None = None,
) -> Dict[str, Set[int]]:
    """
    Build per-domain appln_id sets from IPC-linked technology fields.
    """
    out = {k: set() for k in IPC_FIELDS}
    usecols = ["appln_id", "techn_field"]

    for i, chunk in enumerate(
        pd.read_csv(tech_path, usecols=usecols, chunksize=chunksize, low_memory=False)
    ):
        if max_chunks is not None and i >= max_chunks:
            break
        chunk = chunk[chunk["appln_id"].isin(target_appln_ids)].copy()
        if chunk.empty:
            continue

        chunk["techn_field"] = chunk["techn_field"].astype(str).str.strip()
        for domain, fields in IPC_FIELDS.items():
            ids = chunk.loc[chunk["techn_field"].isin(fields), "appln_id"].unique()
            out[domain].update(ids.tolist())

        if (i + 1) % 5 == 0:
            print(f"  IPC chunks processed: {(i + 1) * chunksize:,} rows")

    return out


def _to_csv_path(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def _domain_label(appln_id: int, domain_sets: Dict[str, Set[int]]) -> str:
    labels = [d for d, ids in domain_sets.items() if appln_id in ids]
    return "|".join(sorted(labels)) if labels else ""


def _source_label(
    appln_id: int,
    cpc_sets: Dict[str, Set[int]],
    ipc_sets: Dict[str, Set[int]],
) -> str:
    sources = []
    for d in cpc_sets:
        if appln_id in cpc_sets[d]:
            sources.append(f"{d}:cpc")
        elif appln_id in ipc_sets[d]:
            sources.append(f"{d}:ipc")
    return "|".join(sorted(sources)) if sources else ""


def _coverage_table(
    appln_country_df: pd.DataFrame,
    name: str,
    ids: Iterable[int],
) -> pd.DataFrame:
    ids = set(ids)
    temp = appln_country_df.copy()
    temp["in_set"] = temp["appln_id"].isin(ids)

    by_country = (
        temp.groupby("country_code", as_index=False)
        .agg(total_patents=("appln_id", "nunique"), tagged_patents=("in_set", "sum"))
        .assign(domain=name)
    )
    by_country["coverage_pct"] = by_country["tagged_patents"] / by_country["total_patents"] * 100
    return by_country[["domain", "country_code", "total_patents", "tagged_patents", "coverage_pct"]]


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Build domain subsets using CPC + IPC (reuse linked CPC file, add IPC, then merge)."
        )
    )
    parser.add_argument(
        "--appln-limit",
        type=int,
        default=None,
        help="Optional: limit number of unique appln_id for a quick dry run.",
    )
    parser.add_argument(
        "--max-chunks",
        type=int,
        default=None,
        help=(
            "Optional: process only first N chunks in CPC-linked/IPC files "
            "for a quick dry run."
        ),
    )
    args = parser.parse_args()

    _ensure_inputs_exist()
    print("Loading cleaned Global South dataset...")
    df = pd.read_csv(GLOBAL_SOUTH_FILE, low_memory=False)
    if "appln_id" not in df.columns or "country_code" not in df.columns:
        raise ValueError("Input file must contain appln_id and country_code columns.")

    target_appln_ids = set(df["appln_id"].unique().tolist())
    if args.appln_limit is not None:
        target_appln_ids = set(sorted(target_appln_ids)[: args.appln_limit])
        df = df[df["appln_id"].isin(target_appln_ids)].copy()
    print(f"  Rows: {len(df):,}")
    print(f"  Unique appln_id: {len(target_appln_ids):,}")

    print("\nBuilding CPC-based appln_id sets from linked CPC file...")
    cpc_sets = _build_appln_sets_from_cpc_linked_file(
        CPC_LINKED_FILE, target_appln_ids, max_chunks=args.max_chunks
    )
    for d, ids in cpc_sets.items():
        print(f"  CPC {d}: {len(ids):,} appln_id")

    print("\nBuilding IPC appln_id sets (from tech_all technology fields)...")
    ipc_sets = _build_appln_sets_from_ipc_fields(
        TECH_FILE, target_appln_ids, max_chunks=args.max_chunks
    )
    for d, ids in ipc_sets.items():
        print(f"  IPC {d}: {len(ids):,} appln_id")

    # Final domain sets are the union of CPC and IPC evidence.
    domain_sets = {d: cpc_sets[d] | ipc_sets[d] for d in cpc_sets}
    print("\nUnion sets (CPC + IPC):")
    for d, ids in domain_sets.items():
        print(f"  {d}: {len(ids):,} appln_id")

    print("\nAdding per-row domain and source tags...")
    unique_appln = pd.DataFrame({"appln_id": sorted(target_appln_ids)})
    unique_appln["domain_tags"] = unique_appln["appln_id"].apply(lambda x: _domain_label(x, domain_sets))
    unique_appln["domain_source_tags"] = unique_appln["appln_id"].apply(
        lambda x: _source_label(x, cpc_sets, ipc_sets)
    )
    tagged_df = df.merge(unique_appln, on="appln_id", how="left")

    _to_csv_path(TAGGED_OUTPUT)
    tagged_df.to_csv(TAGGED_OUTPUT, index=False, encoding="utf-8")
    print(f"  Saved tagged file: {TAGGED_OUTPUT}")

    print("\nWriting domain subset files...")
    computing_df = tagged_df[tagged_df["appln_id"].isin(domain_sets["computing"])].copy()
    env_df = tagged_df[tagged_df["appln_id"].isin(domain_sets["environmental_technology"])].copy()
    med_df = tagged_df[tagged_df["appln_id"].isin(domain_sets["medicine"])].copy()

    for out_path in [COMPUTING_OUTPUT, ENV_OUTPUT, MED_OUTPUT]:
        _to_csv_path(out_path)

    computing_df.to_csv(COMPUTING_OUTPUT, index=False, encoding="utf-8")
    env_df.to_csv(ENV_OUTPUT, index=False, encoding="utf-8")
    med_df.to_csv(MED_OUTPUT, index=False, encoding="utf-8")
    print(f"  Saved: {COMPUTING_OUTPUT} ({len(computing_df):,} rows)")
    print(f"  Saved: {ENV_OUTPUT} ({len(env_df):,} rows)")
    print(f"  Saved: {MED_OUTPUT} ({len(med_df):,} rows)")

    print("\nBuilding coverage summary table...")
    appln_country = df[["appln_id", "country_code"]].drop_duplicates()
    tables = []
    for domain in ["computing", "environmental_technology", "medicine"]:
        tables.append(_coverage_table(appln_country, f"{domain}_cpc_only", cpc_sets[domain]))
        tables.append(_coverage_table(appln_country, f"{domain}_cpc_plus_ipc", domain_sets[domain]))
    summary = pd.concat(tables, ignore_index=True)

    _to_csv_path(SUMMARY_OUTPUT)
    summary.to_csv(SUMMARY_OUTPUT, index=False, encoding="utf-8")
    print(f"  Saved summary: {SUMMARY_OUTPUT}")
    print("\nDone.")


if __name__ == "__main__":
    main()
