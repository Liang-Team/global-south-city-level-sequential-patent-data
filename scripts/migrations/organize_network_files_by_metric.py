"""
Organize analysis-ready network CSV files into metric subfolders.

Current (flat) example:
    data/02_analysis_ready/network/domain/computing/annual/betweenness_computing_annual_edges_2000.csv

Target (grouped by metric):
    data/02_analysis_ready/network/domain/computing/annual/betweenness/betweenness_computing_annual_edges_2000.csv

Also updates matching `path` rows in `data/03_documentation/dataset_catalog.csv`.

Usage (from repository root):
    python3 scripts/migrations/organize_network_files_by_metric.py
    python3 scripts/migrations/organize_network_files_by_metric.py --apply
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import argparse
import csv


METRICS = {"betweenness", "degree", "pagerank"}
WINDOWS = {"annual", "y3", "y5"}


@dataclass(frozen=True)
class MovePlan:
    old_abs: Path
    new_abs: Path
    old_rel: str
    new_rel: str


def build_move_plan(project_root: Path) -> list[MovePlan]:
    network_root = project_root / "data" / "02_analysis_ready" / "network"
    plans: list[MovePlan] = []

    for csv_file in sorted(network_root.rglob("*.csv")):
        rel = csv_file.relative_to(network_root)
        parts = rel.parts
        # Support:
        #   general/<window>/<file>.csv
        #   domain/<domain>/<window>/<file>.csv
        if len(parts) == 3 and parts[0] == "general" and parts[1] in WINDOWS:
            base_dir = network_root / parts[0] / parts[1]
            filename = parts[2]
        elif len(parts) == 4 and parts[0] == "domain" and parts[2] in WINDOWS:
            base_dir = network_root / parts[0] / parts[1] / parts[2]
            filename = parts[3]
        else:
            # Already nested or unsupported structure.
            continue

        metric = filename.split("_", 1)[0]
        if metric not in METRICS:
            continue

        new_abs = base_dir / metric / filename
        if new_abs == csv_file:
            continue

        old_rel_under_repo = (Path("data/02_analysis_ready/network") / rel).as_posix()
        new_rel_under_repo = (Path("data/02_analysis_ready/network") / new_abs.relative_to(network_root)).as_posix()
        plans.append(
            MovePlan(
                old_abs=csv_file,
                new_abs=new_abs,
                old_rel=old_rel_under_repo,
                new_rel=new_rel_under_repo,
            )
        )

    return plans


def ensure_no_collisions(plans: list[MovePlan]) -> None:
    seen: dict[Path, Path] = {}
    for p in plans:
        if p.new_abs in seen and seen[p.new_abs] != p.old_abs:
            raise RuntimeError(f"Collision: {seen[p.new_abs]} and {p.old_abs} -> {p.new_abs}")
        seen[p.new_abs] = p.old_abs


def update_dataset_catalog(project_root: Path, mapping: dict[str, str]) -> int:
    catalog = project_root / "data" / "03_documentation" / "dataset_catalog.csv"
    if not catalog.exists():
        return 0

    with catalog.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
        fieldnames = list(rows[0].keys()) if rows else []

    updated = 0
    for row in rows:
        old_path = row.get("path", "")
        if old_path in mapping:
            row["path"] = mapping[old_path]
            row["dataset_id"] = Path(row["path"]).stem
            row["last_updated"] = "2026-04-17"
            updated += 1

    if updated > 0:
        with catalog.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    return updated


def main() -> None:
    parser = argparse.ArgumentParser(description="Organize analysis-ready network CSV files by metric subfolder.")
    parser.add_argument("--apply", action="store_true", help="Apply file moves and catalog updates.")
    parser.add_argument("--preview-limit", type=int, default=20, help="How many planned moves to print.")
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[2]
    plans = build_move_plan(project_root)
    ensure_no_collisions(plans)

    print(f"Planned moves: {len(plans):,}")
    for i, p in enumerate(plans[: max(args.preview_limit, 0)], start=1):
        print(f"[{i}] {p.old_rel} -> {p.new_rel}")
    if len(plans) > args.preview_limit:
        print(f"... ({len(plans) - args.preview_limit:,} more)")

    if not args.apply:
        print("\nDry-run complete. Re-run with --apply to move files.")
        return

    moved = 0
    mapping: dict[str, str] = {}
    for p in plans:
        if not p.old_abs.exists():
            continue
        p.new_abs.parent.mkdir(parents=True, exist_ok=True)
        if p.new_abs.exists() and p.new_abs != p.old_abs:
            raise FileExistsError(f"Target exists: {p.new_abs}")
        p.old_abs.rename(p.new_abs)
        mapping[p.old_rel] = p.new_rel
        moved += 1

    catalog_updates = update_dataset_catalog(project_root, mapping)
    print(f"\nMoved files: {moved:,}")
    print(f"Updated catalog rows: {catalog_updates:,}")
    print("Done.")


if __name__ == "__main__":
    main()
