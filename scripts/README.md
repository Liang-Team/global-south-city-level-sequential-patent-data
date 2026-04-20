# Scripts

Small utilities and shared path helpers for this repository.

If you only want to use the released CSV files, you can ignore this folder.
If you want to reproduce results or maintain the pipeline, keep this folder.

## Layout

| Path | Purpose |
|------|---------|
| `path_config.py` | Canonical `data/` subpaths for Python jobs (`from scripts.path_config import …`). |
| `repo/` | Git and disk hygiene (large files, history rewrites). |
| `migrations/` | One-off or rare data-layout maintenance (network CSV names and folders; updates `dataset_catalog.csv` when run). |

## Git and large files

See [documentation/git.md](../documentation/git.md).

## Migrations

Run from the repository root unless noted otherwise.

```bash
python3 scripts/migrations/rename_network_analysis_ready_filenames.py
python3 scripts/migrations/organize_network_files_by_metric.py
```

Add `--apply` when you intend to change files on disk.
