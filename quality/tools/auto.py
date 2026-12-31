#!/usr/bin/env python3
"""「この指摘を自動で直す」を、固定応答のモデルで 日英 × 明暗 × 1024/1440 px に通す。SARIF の取り込みから書き出しまで。

役に立たないテストの作り直し、人の採用を待つこと、裏付けの表示、通信を足す修正を試さず止めること、
外の場所を指す SARIF で何も開かないことを確かめる。 使い方: auto.py [画像の保存先]
"""
import concurrent.futures, json, os, pathlib, shutil, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
APP = os.environ.get("HEMOSTAT_APP", str(ROOT / ".build/hemostat"))
SRC = """/// 口座から引き出す
namespace bank

pub struct Short { pub need: u64 }
pub fn withdraw(balance: u64, amount: u64) -> u64 fails { Short } {
    if amount == 0 { fail Short { need: 0 } }
    if balance > amount { balance - amount } else { 0 }
}
"""
TESTS = 'namespace bank\n\ntest "引き出した分だけ減る" { assert withdraw(9, 5)? == 4 }\n'
MODEL = r'''
import sys
t = sys.stdin.read()
net = "RISKY" in sys.argv
if "<tests>" in t:
    if "your previous reply" in t:
        print('<reason>残高を超える額は Short で失敗するはずです。いまのコードは 0 を返します。</reason><assumption>手数料はありません</assumption><tests>\ntest "残高を超えると失敗する" { let r = withdraw(3, 5) catch { Short { .. } => 999 }; assert r == 999 }\n</tests><done/>')
    else:
        print('<reason>ちょうどの額</reason><tests>\ntest "ちょうどで 0 になる" { assert withdraw(5, 5)? == 0 }\n</tests><done/>')
else:
    extra = "\n}\n\npub fn notify() needs { std.sys.Net } {" if net else ""
    print('<reason>引く前に残高と比べます。</reason><edit path="src/bank.blood">\n<find>\n    if balance > amount { balance - amount } else { 0 }\n</find>\n<replace>\n    if amount > balance { fail Short { need: amount - balance } }\n    balance - amount' + extra + '\n</replace>\n</edit><done/>')
'''


def sarif(uri, line):
    return json.dumps({"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "Example", "rules": [{"id": "EX1", "shortDescription": {"text": "残高より多く引き出せる"}, "properties": {"security-severity": "7.5"}}]}},
        "results": [{"ruleId": "EX1", "level": "error", "message": {"text": "残高より多く引き出せる"}, "locations": [{"physicalLocation": {"artifactLocation": {"uri": uri}, "region": {"startLine": line}}}]}]}]}, ensure_ascii=False)


def one(case, out, base):
    lang, theme, w, h, risky = case
    name = f"{lang}-{theme}-{w}" + ("-risky" if risky else "")
    p, home = base / name / "bank", base / name / "home"
    (p / "src").mkdir(parents=True); home.mkdir()
    (p / "package.blood").write_text('Package { name: "bank" }\n')
    (p / "src/bank.blood").write_text(SRC); (p / "src/bank_tests.blood").write_text(TESTS)
    good, evil = base / name / "good.sarif", base / name / "evil.sarif"
    good.write_text(sarif("src/bank.blood", 7)); evil.write_text(sarif("../../../../etc/passwd", 1))
    (base / name / "model.py").write_text(MODEL)
    (home / "settings.json").write_text(json.dumps(dict(dark=True, lang="ja", engine="Command", port=1234, model="", command=f"python3 {base / name / 'model.py'}" + (" RISKY" if risky else ""), consent=True)))
    say = lambda ja, en: ja if lang == "ja" else en
    n = [0]
    def look(what):
        n[0] += 1
        return "fits\nclear\n" + (f"shot {out}/{name}-{n[0]}-{what}.png\n" if out else "")
    s = f"lang {lang}\ntheme {theme}\nsize {w} {h}\ntrust\n"
    if not risky: s += f"import {evil}\nwait\nkey cmd+3\nabsent root:\nabsent /bin/\n" + look("outside")
    s += f"import {good}\nwait\n" + ("" if risky else "key down\nwait\n") + "key cmd+3\n" + look("finding")
    s += "key cmd+alt+enter\nwait\nkey cmd+4\nexpect " + say("指摘を再現できました", "The finding is reproduced") + "\nreport\n" + look("test")
    s += "key cmd+0\nkey cmd+shift+y\nwait\nkey cmd+4\nreport\n" + look("fix")
    if risky: s += "expect " + say("内容を読んだので試す", "I have read it. Try it") + "\n"
    else: s += "key cmd+0\nkey cmd+shift+y\nwait\nkey cmd+5\nexpect " + say("裏付けあり", "Evidence:") + "\nreport\n" + look("proof") + "key cmd+shift+enter\nkey cmd+e\nreport\n" + look("export")
    f = base / f"{name}.txt"; f.write_text(s)
    r = subprocess.run([APP, "--at-code", "--script", str(f), str(p)], env={**os.environ, "HEMOSTAT_HOME": str(home)}, capture_output=True, text=True, timeout=170)
    bad = [] if r.returncode == 0 else ["\n".join(r.stderr.strip().split("\n")[:2])]
    rows = [json.loads(x) for x in r.stdout.splitlines() if x.startswith("{")]
    def want(ok, what):
        if not ok: bad.append(what)
    if len(rows) == (2 if risky else 4):
        want(rows[0]["is_test"] and rows[0]["round"] == 1 and rows[0]["auto"], "役に立たないテストを 1 回直させ、採用を待つ")
        want("fail Short { need: amount" not in rows[1]["code"] or rows[1]["proposed"], "修正は提案のまま")
        if risky: want(rows[1]["trial"] == "NotRun", "通信を足す修正は、許すまで動かさない")
        else: want(rows[1]["trial"] == "Passed" and rows[2]["after"] == "Passed" and rows[2]["proven"] == 1 and not rows[2]["auto"], "裏付けのある合格で止まる")
    elif not bad: bad.append(f"報告が {len(rows)} 件")
    want((p / "src/bank.blood").read_text() == SRC and (p / "src/bank_tests.blood").read_text() == TESTS, "保存するまで元のファイルは変わらない")
    return name, bad


def main():
    out = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else None
    if out: out.mkdir(parents=True, exist_ok=True)
    base = pathlib.Path(tempfile.mkdtemp(prefix="hemostat-auto-"))
    cases = [(l, t, w, h, False) for l in ("ja", "en") for t in ("dark", "light") for w, h in ((1024, 700), (1440, 900))]
    cases += [("ja", "dark", 1440, 900, True), ("en", "light", 1024, 700, True)]
    try:
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            rows = list(ex.map(lambda c: one(c, out, base), cases))
    finally:
        shutil.rmtree(base, ignore_errors=True)
    for n, bad in rows: print("ok" if not bad else "NG", n, "; ".join(bad))
    return any(b for _, b in rows)


if __name__ == "__main__":
    sys.exit(main())
