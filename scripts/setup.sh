#!/bin/sh
# 固定版の Blood をプロジェクト内（.toolchain/）に入れる。PATH やホームは変更しない。
set -eu
root=$(cd "$(dirname "$0")/.." && pwd -P)
ver=0.0.27
archive="blood-$ver-macos-arm64.tar.gz"
base="https://github.com/anomalyco/blood/releases/download/v$ver"
dest="$root/.toolchain/blood-$ver"
[ "$(uname -sm)" = "Darwin arm64" ] || { echo "macOS / Apple Silicon 専用です" >&2; exit 1; }
if [ -x "$dest/blood" ]; then echo "導入済み: $("$dest/blood" --version)"; exit 0; fi
mkdir -p "$root/.toolchain/dl"
cd "$root/.toolchain/dl"
[ -f "$archive" ] || curl -fL "$base/$archive" -o "$archive"
curl -fsSL "$base/SHA256SUMS.txt" -o SHA256SUMS.txt
grep "  $archive\$" SHA256SUMS.txt | shasum -a 256 -c -
tmp="$dest.tmp.$$"
mkdir -p "$tmp"
tar xzf "$archive" -C "$tmp"
mv "$tmp" "$dest"
"$dest/blood" --version
