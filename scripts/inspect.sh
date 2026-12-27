#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
#
# Inspects a built nvattest binary: architecture, minimum OS, code signature
# and, above all, that it depends only on libraries shipped with the OS.
# Fails if any other shared library is linked.
#
# Usage: inspect.sh <nvattest-binary>

set -euo pipefail

BIN=$1
file "$BIN"

if [ "$(uname)" = "Darwin" ]; then
  echo "== Linked libraries"
  otool -L "$BIN"
  NON_SYSTEM=$(otool -L "$BIN" | tail -n +2 | awk '{print $1}' | grep -v -E '^(/usr/lib/|/System/Library/)' || true)
  if [ -n "$NON_SYSTEM" ]; then
    echo "ERROR: non-system libraries linked:" >&2
    echo "$NON_SYSTEM" >&2
    exit 1
  fi
  echo "== Architectures"
  lipo -archs "$BIN"
  echo "== Minimum macOS / SDK"
  otool -l "$BIN" | grep -A4 LC_BUILD_VERSION | grep -E "minos|sdk" || true
  echo "== Code signature"
  codesign -dv "$BIN" 2>&1 | grep -E "Signature|flags|Identifier" || echo "(unsigned)"
  codesign -v "$BIN" && echo "signature valid"
else
  echo "== Linked libraries"
  ldd "$BIN" || true
fi

echo "== SHA-256"
shasum -a 256 "$BIN" 2>/dev/null || sha256sum "$BIN"
echo "== Version"
"$BIN" version
