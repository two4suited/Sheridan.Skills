#!/usr/bin/env bash
# Installs actionlint for the workflows here (Linux x64), checking the download against its release checksum.
set -euo pipefail
version=1.7.7
sha256=023070a287cd8cccd71515fedc843f1985bf96c436b7effaecce67290e7e0757
dir=$(mktemp -d)
curl -sSfL -o "$dir/actionlint.tar.gz" "https://github.com/rhysd/actionlint/releases/download/v$version/actionlint_${version}_linux_amd64.tar.gz"
echo "$sha256  $dir/actionlint.tar.gz" | sha256sum -c -
tar -xzf "$dir/actionlint.tar.gz" -C "$dir" actionlint
echo "$dir" >> "$GITHUB_PATH"
