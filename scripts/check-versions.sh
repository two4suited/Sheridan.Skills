#!/usr/bin/env bash
# Compares the latest upstream version of each tracked repo against .github/tracked-versions.json.
# Writes the new state to .github/tracked-versions.json and a summary to $GITHUB_OUTPUT (changed, summary).
# Version = latest GitHub release, else highest stable version tag, else short SHA of the default branch HEAD.
# If any lookup fails, it exits with an error and changes nothing.
set -euo pipefail

FILE=.github/tracked-versions.json
[ -f "$FILE" ] || echo '{}' > "$FILE"
new='{}'
summary=""

# Prints the version, or fails. Only "404 Not Found" means that a repo has no release: any other error must not look
# like a version change. `set -e` doesn't apply inside $(...), so each call returns its failure itself.
latest_version() {
  local repo=$1 v err
  err=$(mktemp)
  if v=$(gh api "repos/$repo/releases/latest" --jq .tag_name 2>"$err"); then
    rm -f "$err"
  elif grep -q 'HTTP 404' "$err"; then
    rm -f "$err"
    v=$(gh api --paginate "repos/$repo/tags?per_page=100" --jq '.[].name') || return 1
    # The API doesn't sort tags by version. Skip pre-releases, as releases/latest does.
    v=$(grep -E '^v?[0-9]+(\.[0-9]+)+$' <<<"$v" | sort -V | tail -n 1) || v=""
    if [ -z "$v" ]; then
      v=$(gh api "repos/$repo/commits/HEAD" --jq '.sha[0:7]') || return 1
      [ -n "$v" ] && v="sha-$v"
    fi
  else
    cat "$err" >&2
    rm -f "$err"
    return 1
  fi
  if [ -z "$v" ] || [ "$v" = null ]; then
    echo "No version found for $repo" >&2
    return 1
  fi
  echo "$v"
}

for repo in two4suited/Sheridan.Templates two4suited/Sheridan.Aspire.Pulumi two4suited/Sheridan.Typespec.Aspnet; do
  cur=$(latest_version "$repo") || { echo "Version lookup failed for $repo; $FILE is unchanged." >&2; exit 1; }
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
