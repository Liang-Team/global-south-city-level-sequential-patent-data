#!/bin/bash

# List files larger than a threshold (default 100MB), excluding .git.
# Usage (from repo root): ./scripts/repo/find_large_files.sh [size_in_mb]

MAX_SIZE_MB=${1:-100}

echo "Searching for files larger than ${MAX_SIZE_MB}MB..."
echo ""

find . -type f -size +${MAX_SIZE_MB}M ! -path "./.git/*" ! -path "./.gitignore" 2>/dev/null | while read -r file; do
    if [ -f "$file" ]; then
        file_size=$(du -h "$file" | cut -f1)
        echo "  $file_size  $file"
    fi
done | head -20

echo ""
echo "If a pre-commit hook is enabled, oversized staged files are handled there."
