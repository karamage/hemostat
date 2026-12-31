#!/bin/sh
# 外部通信を試みた時点で強制終了される環境で、デモを最後まで動かす。 使い方: offline.sh [アプリ]
root=$(cd "$(dirname "$0")/../.." && pwd -P)
app=${1:-$root/.build/hemostat}
home=$(mktemp -d)
cat > "$home/demo.txt" <<'T'
key cmd+enter
wait
expect 2 / 3 tests passed
key cmd+k
key enter
wait
key cmd+y
key cmd+n
key cmd+y
key cmd+enter
wait
expect 3 / 3 tests passed
key cmd+shift+enter
key cmd+e
expect Confirmed
T
rule='(version 1)(allow default)(deny network* (remote ip) (with send-signal SIGKILL))'
# 遮断そのものが働いていることを先に確かめる。
if sandbox-exec -p "$rule" /usr/bin/nc -z -w 1 127.0.0.1 9 2>/dev/null; then echo "遮断が働いていません"; exit 2; fi
sandbox-exec -p "$rule" /usr/bin/nc -z -w 1 127.0.0.1 9 2>/dev/null; [ $? -gt 128 ] || { echo "遮断を確認できません"; exit 2; }
HEMOSTAT_HOME="$home/state" sandbox-exec -p "$rule" "$app" --at-code --script "$home/demo.txt"; code=$?
# ペンテストのデモ。隔離は重ねられないので、隔離の道具を隠し、OS に触れないテストだけで通す。
printf 'key alt+cmd+p\nwait\nexpect Attacks that succeeded: 4\nexpect The OS sandbox is unavailable\n' > "$home/pentest.txt"
HEMOSTAT_HOME="$home/pentest" sandbox-exec -p "$rule(deny file-read* (literal \"/usr/bin/sandbox-exec\"))" "$app" --script "$home/pentest.txt" || code=1
# 隔離を重ねられないときは、何も証明せずに止まる。
printf 'key alt+cmd+p\nwait\nexpect The OS sandbox could not start\n' > "$home/nested.txt"
HEMOSTAT_HOME="$home/nested" sandbox-exec -p "$rule" "$app" --script "$home/nested.txt" || code=1
# デモの合成データにある連絡先が、書き出した記録に残っていないこと。
if grep -rlE 'hanako@example\.test|090-0000-0199' "$home/state/demo/contacts/hemostat-reports" 2>/dev/null; then echo "記録に連絡先が残っています"; code=1; fi
ls "$home/state/demo/contacts/hemostat-reports" | wc -l | tr -d ' ' | sed 's/$/ 件の記録/'
rm -rf "$home"
[ $code = 0 ] && echo "ok: 外部通信なしで完走"
exit $code
