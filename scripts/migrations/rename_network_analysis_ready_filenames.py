"""
Rename long network analysis-ready filenames to a concise, stable format.

Old style example:
    betweenness_01_global_south_cities_and_collaborators__02_betweenness_centrality__cpc_codes__computing__by_year__city_network_edges__city_network_edges_2000.csv

New style:
    betweenness_computing_annual_edges_2000.csv

Template:
    {metric}_{domain}_{window}_{entity}_{period}.csv

Also updates `data/03_documentation/dataset_catalog.csv` rows whose `path`
matches renamed files.

Usage (from repository root):
    python3 scripts/migrations/rename_network_analysis_ready_filenames.py
    python3 scripts/migrations/rename_network_analysis_ready_filenames.py --apply
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import argparse
import csv
import re


METRICS = {"degree", "betweenness", "pagerank"}
WINDOW_DIR_TO_TOKEN = {"annual": "annual", "y3": "y3", "y5": "y5"}
KIND_TO_ENTITY = {
    "city_network_edges": "city_edges",
    "city_network_nodes": "city_nodes",
    "inventor_network_edges": "inventor_edges",
    "inventor_network_nodes": "inventor_nodes",
}


@dataclass(frozen=True)
class RenamePlan:
    old_abs: Path
    new_abs: Path
    old_rel: str
    new_rel: str


def domain_from_relative_path(rel: Path) -> str | None:
    """
    Determine domain label from a path under data/02_analysis_ready/network.

    Supports:
    - general/<window>/<file>.csv
    - domain/<domain>/<window>/<file>.csv
    """
    parts = rel.parts
    if len(parts) < 3:
        return None
    if parts[0] == "general":
        return "general"
    if parts[0] == "domain" and len(parts) >= 4:
        return parts[1]
    return None


def parse_kind_period(name: str) -> tuple[str, str] | None:
    """
    Parse long filename into (entity, period).

    - Periodic files -> explicit period (e.g., 2000 or 2000-2002)
    - Aggregate annual files -> period='all'
    """
    # Periodic patterns, e.g.:
    # ...__by_year__inventor_network_edges__inventor_network_edges_2000.csv
    # ...__by_3year__city_network_nodes__city_network_nodes_1998-2000.csv
    for kind, entity in KIND_TO_ENTITY.items():
        marker = f"__{kind}__{kind}_"
        if marker in name and name.endswith(".csv"):
            period = name.split(marker, 1)[1][:-4]
            if period:
                return entity, period

    # Aggregate annual patterns, e.g.:
    # ...__cpc_codes__computing__city_network_edges_computing.csv
    # ...__general__inventor_network_nodes.csv
    for kind, entity in KIND_TO_ENTITY.items():
        if name.endswith(f"__{kind}.csv"):
            return entity, "all"
        # Domain aggregate suffix can repeat domain token at end.
        # Accept any trailing token before .csv after "<kind>_".
        if re.search(rf"__{kind}_[^.]+\.csv$", name):
            return entity, "all"

    return None


def metric_from_filename(name: str) -> str | None:
    """
    Metric is expected as the first token before '_'.
    """
    metric = name.split("_", 1)[0]
    return metric if metric in METRICS else None


def is_long_style_name(name: str) -> bool:
    """
    Long style includes double-underscore legacy segments.
    """
    return "__" in name and "network_" in name


def build_plan(project_root: Path) -> list[RenamePlan]:
    network_root = project_root / "data" / "02_analysis_ready" / "network"
    plans: list[RenamePlan] = []

    for old_abs in sorted(network_root.rglob("*.csv")):
        old_rel_under_network = old_abs.relative_to(network_root)
        name = old_abs.name

        if not is_long_style_name(name):
            continue

        metric = metric_from_filename(name)
        if metric is None:
            continue

        domain = domain_from_relative_path(old_rel_under_network)
        if domain is None:
            continue

        window_dir = old_rel_under_network.parts[-2]
        window = WINDOW_DIR_TO_TOKEN.get(window_dir)
        if window is None:
            continue

        parsed = parse_kind_period(name)
        if parsed is None:
            continue
        entity, period = parsed

        new_name = f"{metric}_{domain}_{window}_{entity}_{period}.csv"
        new_abs = old_abs.with_name(new_name)
        if new_abs == old_abs:
            continue

        old_rel = f"data/02_analysis_ready/network/{old_rel_under_network.as_posix()}"
        new_rel_under_network = old_rel_under_network.with_name(new_name)
        new_rel = f"data/02_analysis_ready/network/{new_rel_under_network.as_posix()}"

        plans.append(
            RenamePlan(
                old_abs=old_abs,
                new_abs=new_abs,
                old_rel=old_rel,
                new_rel=new_rel,
            )
        )

    return plans


def ensure_no_collisions(plans: list[RenamePlan]) -> None:
    targets = {}
    for p in plans:
        if p.new_abs in targets and targets[p.new_abs] != p.old_abs:
            raise RuntimeError(
                f"Collision detected: {p.old_abs} and {targets[p.new_abs]} -> {p.new_abs}"
            )
        targets[p.new_abs] = p.old_abs


def update_dataset_catalog(project_root: Path, mapping: dict[str, str]) -> int:
    """
    Update dataset_catalog.csv path and dataset_id for renamed network files.
    Returns number of rows updated.
    """
    catalog = project_root / "data" / "03_documentation" / "dataset_catalog.csv"
    if not catalog.exists():
        return 0

    with catalog.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
        fieldnames = list(rows[0].keys()) if rows else []

    updated = 0
    for row in rows:
        path = row.get("path", "")
        if path in mapping:
            new_path = mapping[path]
            row["path"] = new_path
            row["dataset_id"] = Path(new_path).stem
            row["last_updated"] = "2026-04-17"
            updated += 1

    if updated > 0:
        with catalog.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    return updated


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Rename long network analysis-ready filenames to concise names."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply renaming and update dataset_catalog.csv.",
    )
    parser.add_argument(
        "--preview-limit",
        type=int,
        default=20,
        help="How many rename examples to print in preview.",
    )
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[2]
    plans = build_plan(project_root)
    ensure_no_collisions(plans)

    print(f"Found {len(plans):,} long-style network files to rename.")
    if not plans:
        print("Nothing to do.")
        return

    show_n = max(0, args.preview_limit)
    for i, p in enumerate(plans[:show_n], start=1):
        print(f"[{i}] {p.old_abs.name} -> {p.new_abs.name}")
    if len(plans) > show_n:
        print(f"... ({len(plans) - show_n:,} more)")

    if not args.apply:
        print("\nDry-run complete. Re-run with --apply to rename files.")
        return

    mapping: dict[str, str] = {}
    renamed = 0
    for p in plans:
        if not p.old_abs.exists():
            continue
        if p.new_abs.exists() and p.new_abs != p.old_abs:
            raise FileExistsError(f"Target already exists: {p.new_abs}")
        p.old_abs.rename(p.new_abs)
        mapping[p.old_rel] = p.new_rel
        renamed += 1

    catalog_updated = update_dataset_catalog(project_root, mapping)
    print(f"\nRenamed files: {renamed:,}")
    print(f"Updated catalog rows: {catalog_updated:,}")
    print("Done.")


if __name__ == "__main__":
    main()
