# Git and large files

This repository avoids committing files larger than GitHub’s size limit (about 100MB). Local clones may use a pre-commit hook and small helper scripts under `scripts/repo/`.

## Pre-commit hook

If configured, `.git/hooks/pre-commit` runs before each commit and can:

- detect staged files over the size limit
- block the commit
- add those paths to `.gitignore` and unstage them

Adjust the limit in the hook (e.g. `MAX_SIZE_MB=100`).

## Find large files

From the repository root:

```bash
./scripts/repo/find_large_files.sh
./scripts/repo/find_large_files.sh 50
```

Other useful checks:

```bash
find . -type f -size +100M ! -path "./.git/*"
du -h path/to/file.csv
```

## Notes

- Large-file handling does **not** delete data from your disk; it only affects what git will commit.
- Rewriting history to drop blobs that were already committed is a separate, risky step; see `scripts/repo/remove_large_files_from_history.sh` only if you intend to rewrite history and coordinate with anyone using the same remote.
