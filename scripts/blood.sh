#!/bin/sh
# 固定版の blood を実行する。
root=$(cd "$(dirname "$0")/.." && pwd -P)
exec "$root/.toolchain/blood-0.0.27/blood" "$@"
