#!/bin/sh
# 受け入れ基準の確認を 1 回分まとめて行う。性能だけは他と重ねず、最初に単独で測る。
# 使い方: round.sh 回の番号   結果は quality/results/round-番号/ に残る。
root=$(cd "$(dirname "$0")/../.." && pwd -P); cd "$root"
n=${1:?回の番号}; out=quality/results/round-$n; mkdir -p "$out"; app=dist/Hemostat.app/Contents/MacOS/Hemostat
rm -f "$out"/*.log "$out"/*.rc
step() { name=$1; shift; "$@" >"$out/$name.log" 2>&1; echo $? >"$out/$name.rc"; }
scripts/blood.sh build cli --release -o .build/hemotool >/dev/null 2>&1
{ sw_vers -productVersion; sysctl -n hw.model machdep.cpu.brand_string hw.ncpu hw.memsize; shasum -a 256 .build/hemostat | cut -d' ' -f1; date -u +%FT%TZ; } >"$out/env.txt"
step bench python3 quality/tools/bench.py "$out/bench.json"
step core env BLOOD_NO_VERDICT_CACHE=1 BLOOD_JOBS=4 scripts/blood.sh test core & step app env BLOOD_NO_VERDICT_CACHE=1 BLOOD_JOBS=4 scripts/blood.sh test app & wait
step random scripts/seeds.sh app でたらめな操作 1000 &
# 種は回ごとに変える。同じ 100 通りを 2 度通すだけにしない。
step kill python3 quality/tools/kill.py 100 $((n * 1000 + 1)) & wait
# 画面の検査は、中で攻撃と修正のテストを何本も動かす。ほかと重ねると時間切れになるので、先に単独で通す。
step screens python3 quality/tools/screens.py
step auto python3 quality/tools/auto.py &
step offline quality/tools/offline.sh "$app" &
{ step contract env HEMOSTAT_APP="$root/$app" python3 quality/tools/contract.py; step diagnosis env HEMOSTAT_APP="$root/$app" python3 quality/tools/diagnosis.py; } &
step untrusted env HEMOSTAT_APP="$app" python3 quality/tools/untrusted.py & wait
# 隔離の対照は一時フォルダで実際に書き込み、接続する。ほかの検査とは重ねない。
step pentest python3 quality/tools/pentest.py
bad=0
for f in "$out"/*.rc; do c=$(cat "$f"); b=$(basename "$f" .rc); [ "$c" = 0 ] || bad=1; echo "$b: exit $c  $(grep -v '^ *$' "$out/$b.log" | tail -1 | cut -c1-200)"; done | tee "$out/summary.txt"
grep -q 'exit [1-9]' "$out/summary.txt" && exit 1; echo "round $n: ok" | tee -a "$out/summary.txt"
