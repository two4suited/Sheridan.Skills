#!/usr/bin/env bash
# Compares the latest upstream version of each tracked repo against .github/tracked-versions.json.
# Writes the new state to .github/tracked-versions.json and a summary to $GITHUB_OUTPUT (changed, summary).
# Version = latest GitHub release, else latest tag, else short SHA of the default branch HEAD.
set -euo pipefail

FILE=.github/tracked-versions.json
[ -f "$FILE" ] || echo '{}' > "$FILE"
new='{}'
summary=""

latest_version() {
  local repo=$1 v
  v=$(gh release view -R "$repo" --json tagName --jq .tagName 2>/dev/null || true)
  [ -z "$v" ] && v=$(gh api "repos/$repo/tags" --jq '.[0].name // empty' 2>/dev/null || true)
  [ -z "$v" ] && v="sha-$(gh api "repos/$repo/commits/HEAD" --jq '.sha[0:7]')"
  echo "$v"
}

for repo in two4suited/Sheridan.Templates two4suited/Sheridan.Aspire.Pulumi two4suited/Sheridan.Typespec.Aspnet; do
  cur=$(latest_version "$repo")
  old=$(jq -r --arg r "$repo" '.[$r] // "none"' "$FILE")
  new=$(jq --arg r "$repo" --arg v "$cur" '.[$r]=$v' <<<"$new")
  if [ "$cur" != "$old" ]; then
    summary+="- $repo: $old -> $cur"$'\n'
  fi
done

echo "$new" | jq -S . > "$FILE"
{
  echo "changed=$([ -n "$summary" ] && echo true || echo false)"
  echo "summary<<EOF"
  printf '%s' "$summary"
  echo "EOF"
} >> "${GITHUB_OUTPUT:-/dev/stdout}"
