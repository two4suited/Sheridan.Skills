#!/usr/bin/env bash
# The check to run before merging: every skill has valid frontmatter. Needs Python 3 with PyYAML.
set -euo pipefail
cd "$(dirname "$0")/.."

python3 -c 'import yaml' 2>/dev/null || { echo "Install PyYAML first: python3 -m pip install --user pyyaml" >&2; exit 1; }
python3 scripts/check-skills.py
