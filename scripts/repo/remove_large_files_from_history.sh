#!/bin/bash

# Remove specific paths from all git history (rewrites commits). Use rarely.
# Edit LARGE_FILES below, then run from repo root. Requires git filter-branch.

set -e

LARGE_FILES=(
    "data/cleaned_data/general_data/geoc_inv_person_global_south.csv"
    "data/cleaned_data/general_data/geoc_inv_person_global_south_with_cpc.csv"
)

echo "WARNING: This rewrites git history."
echo "Planned removals:"
for file in "${LARGE_FILES[@]}"; do
    echo "  - $file"
done
echo ""
echo "Have a backup and coordinate with anyone using this remote."
read -p "Continue? (yes/no): " confirm

if [ "$confirm" != "yes" ]; then
    echo "Aborted."
    exit 1
fi

echo ""
for file in "${LARGE_FILES[@]}"; do
    echo "Removing $file from history..."
    git filter-branch --force --index-filter \
        "git rm --cached --ignore-unmatch '$file'" \
        --prune-empty --tag-name-filter cat -- --all
done

echo ""
echo "Next: verify with git log, then force-push if appropriate."
echo "Optional cleanup after filter-branch:"
echo "  git for-each-ref --format='delete %(refname)' refs/original | git update-ref --stdin"
echo "  git reflog expire --expire=now --all"
echo "  git gc --prune=now --aggressive"
