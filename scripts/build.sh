#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
#
# Builds the nvattest CLI (NVIDIA attestation SDK 1.2.2) with static vcpkg
# dependencies (OpenSSL, curl, libxml2, xmlsec, zlib). The same recipe is used
# on Linux and macOS so that their verdicts can be compared one to one.
#
# Usage: build.sh <nvidia-source-dir> <build-dir> <vcpkg-triplet>
# Requires: VCPKG_ROOT (vcpkg at vcpkg.json's builtin-baseline), CMake, Ninja,
# a C/C++ compiler and a Rust toolchain (regorus, a dependency of the SDK).
# Written for bash 3.2 (the macOS system bash).

set -euo pipefail

if [ $# -ne 3 ]; then
  echo "Usage: $0 <nvidia-source-dir> <build-dir> <vcpkg-triplet>" >&2
  exit 2
fi
SRC=$1
OUT=$2
TRIPLET=$3
HERE=$(cd "$(dirname "$0")/.." && pwd)
: "${VCPKG_ROOT:?VCPKG_ROOT is not set}"

EXTRA=""
case "$TRIPLET" in
  arm64-osx-nvat)
    export MACOSX_DEPLOYMENT_TARGET=11.0
    EXTRA="-DCMAKE_OSX_ARCHITECTURES=arm64 -DCMAKE_OSX_DEPLOYMENT_TARGET=11.0"
    ;;
  x64-osx-nvat)
    export MACOSX_DEPLOYMENT_TARGET=10.15
    EXTRA="-DCMAKE_OSX_ARCHITECTURES=x86_64 -DCMAKE_OSX_DEPLOYMENT_TARGET=10.15"
    ;;
esac

INSTALLED="$OUT/vcpkg_installed"
"$VCPKG_ROOT/vcpkg" install \
  --triplet "$TRIPLET" \
  --overlay-triplets="$HERE/triplets" \
  --x-manifest-root="$HERE" \
  --x-install-root="$INSTALLED"

export PKG_CONFIG_PATH="$INSTALLED/$TRIPLET/lib/pkgconfig"

# --compile-no-warning-as-error: the CLI turns warnings into errors, and a
# compiler other than the one NVIDIA tests with may warn where theirs does not.
# EXTRA is intentionally unquoted: it holds zero or more separate arguments.
# shellcheck disable=SC2086
cmake -S "$SRC/nv-attestation-cli" -B "$OUT" -G Ninja \
  --compile-no-warning-as-error \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_TOOLCHAIN_FILE="$VCPKG_ROOT/scripts/buildsystems/vcpkg.cmake" \
  -DVCPKG_TARGET_TRIPLET="$TRIPLET" \
  -DVCPKG_OVERLAY_TRIPLETS="$HERE/triplets" \
  -DVCPKG_INSTALLED_DIR="$INSTALLED" \
  -DVCPKG_MANIFEST_MODE=OFF \
  -DPKG_CONFIG_EXECUTABLE="$INSTALLED/$TRIPLET/tools/pkgconf/pkgconf" \
  -DUSE_SYSTEM_DEPS=ON \
  -DBUILD_SHARED_LIBS=OFF \
  -DBUILD_TESTING=OFF \
  $EXTRA

cmake --build "$OUT" --target nvattest
"$OUT/nvattest" version
