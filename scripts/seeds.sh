#!/bin/sh
# 乱数を使う試験を、独立した範囲に分けて並列に実行する。 使い方: seeds.sh PACKAGE TEXT TOTAL
root=$(cd "$(dirname "$0")/.." && pwd -P); cd "$root"
pkg=$1; name=$2; total=$3; parts=5; each=$(( (total + parts - 1) / parts ))
tmp=$(mktemp -d); i=0
scripts/blood.sh check "$pkg" >/dev/null || exit 1
while [ $i -lt $parts ]; do
  ( scripts/blood.sh test "$pkg" -k "$name" --engine native --seeds "$((i * each)):$each" >"$tmp/$i" 2>&1; echo $? >"$tmp/$i.rc" ) &
  i=$((i + 1))
done
wait
bad=0; i=0
while [ $i -lt $parts ]; do
  if [ "$(cat "$tmp/$i.rc")" != 0 ]; then bad=1; cat "$tmp/$i"; else grep -E "cases=|^ok" "$tmp/$i"; fi
  i=$((i + 1))
done
rm -rf "$tmp"; exit $bad
