#!/usr/bin/env bash
# Install the pinned Linux x86_64 CI toolchain into the runner's temporary directory.
set -euo pipefail
archive="$RUNNER_TEMP/openproof-lean.tar.zst"
curl --fail --silent --show-error --location --retry 3 \
  https://github.com/leanprover/lean4/releases/download/v4.36.0/lean-4.36.0-linux.tar.zst -o "$archive"
echo "2b7ab1ed8b92d2e6abfaf41344823b510064dbc9c0260cac73eb496ab2dea6eb  $archive" | sha256sum -c -
tar --zstd -xf "$archive" -C "$RUNNER_TEMP"
rm "$archive"
echo "$RUNNER_TEMP/lean-4.36.0-linux/bin" >> "$GITHUB_PATH"
