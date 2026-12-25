#!/usr/bin/env bash
# The check to run before merging: every skill and the plugin manifest are valid, the docs site builds, and, when the
# branch changes a skill with code samples (or their check), the samples build. Needs Python 3 with PyYAML and Node.js
# 22.12 or later; the samples also need the .NET 11 SDK and actionlint.
set -euo pipefail
cd "$(dirname "$0")/.."

python3 -c 'import yaml' 2>/dev/null || { echo "Install PyYAML first: python3 -m pip install --user pyyaml" >&2; exit 1; }
python3 scripts/check-skills.py
python3 scripts/check-samples.py --markers
(cd docs && npm ci --no-audit --no-fund && npm run build)

# Files with samples that differ from main, committed or not.
changed=$(git diff --name-only "$(git merge-base origin/main HEAD)" && git ls-files --others --exclude-standard)
samples=no
while IFS= read -r file; do
  if [ "$file" = scripts/check-samples.py ] || { [ -f "$file" ] && grep -q '^<!-- sample:' "$file"; }; then
    samples=yes
  fi
done <<<"$changed"

if [ "$samples" = yes ]; then
  python3 scripts/check-samples.py
else
  echo "No skill with code samples changed; scripts/check-samples.py was not run."
fi
