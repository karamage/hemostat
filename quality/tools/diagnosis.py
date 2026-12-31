#!/usr/bin/env python3
"""外部の報告も AI も使わずに、同梱デモでセキュリティ診断の手順 1〜5 を最後まで通す。日英 × 明暗 × 1024/1440 px を並行に動かす。

登録前を「違反なし」と言わないこと、テストを確かめた分だけ違反が出ること、期待値の表示に連絡先が残らないこと、
直すと同じ要件が合格に変わること、確認済みの後も編集で要再確認に戻ること、hemotool が同じ判定を返すことを見る。
使い方: diagnosis.py [画像の保存先]
"""
import concurrent.futures, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
APP = os.environ.get("HEMOSTAT_APP", str(ROOT / ".build/hemostat"))
TOOL = os.environ.get("HEMOTOOL", str(ROOT / ".build/hemotool"))
BLOOD = os.environ.get("HEMOSTAT_BLOOD", str(ROOT / ".toolchain/blood-0.0.27/blood"))
LEAK = re.compile(r"hanako@|taro@|jiro@|0[789]0-\d{4}-\d{4}")
STEPS = ["open", "pick", "write", "tie", "violated", "report-rule", "unproven", "test", "test-kept", "both", "compare", "choose", "fixed", "confirm", "stale", "recheck", "record"]


def one(case, out, base):
    lang, theme, w, h = case
    name = f"{lang}-{theme}-{w}"
    home = base / name
    n = [0]

    def step(keys):
        what = STEPS[n[0]]; n[0] += 1
        s = keys.replace(";", "\n") + "\nwait\nfits\nclear\nreport\n"
        return s + (f"shot {out}/{name}-{n[0]:02}-{what}.png\n" if out else "")

    ja = lang == "ja"
    nxt = "click insp/next|top/step"
    pick = "調べる関数を選ぶ" if ja else "Choose a function"
    s = f"lang {lang}\ntheme {theme}\nsize {w} {h}\nwait\n"
    s += step("menu " + ("外部の報告がないデモを開く" if ja else "Open the demo without an outside report") + f";wait;lang {lang};theme {theme};size {w} {h}")
    s += step(f"menu {pick};text log.line;key enter")
    s += step(nxt + ";text " + ("メールと電話番号を伏せる" if ja else "Mask email and phone") + ";key enter")
    s += step("click ~" + ("結び付ける 連絡先を伏せて記録する" if ja else "Link masks contacts in log output"))
    s += step(nxt)
    s += step(f"menu {pick};text log.report;key enter;" + nxt + ";text " + ("全行で連絡先を伏せる" if ja else "Mask contacts across all lines") + ";key enter")
    s += step("key shift+cmd+r")
    s += step(nxt)
    s += step("key cmd+0;key shift+cmd+y")
    s += step("key shift+cmd+r")
    s += step(("key shift+cmd+d;" if w < 1200 else "") + "click side/d0;key alt+cmd+a")
    s += step("pick")
    s += step("key cmd+0;key shift+cmd+y;key shift+cmd+r")
    s += step("key shift+cmd+enter")
    s += step("goto src/log.blood 7;key end;key enter;text let _ = e.user")
    s += step("key shift+cmd+r")
    s += step("key alt+cmd+s;wait;menu " + ("診断の記録を書き出す（Markdown と JSON）" if ja else "Export the diagnosis (Markdown and JSON)"))
    f = base / f"{name}.txt"
    f.write_text(s)
    t = time.time()
    r = subprocess.run([APP, "--at-code", "--script", str(f)], env={**os.environ, "HEMOSTAT_HOME": str(home)}, capture_output=True, text=True, timeout=170)
    bad = [] if r.returncode == 0 else ["\n".join(r.stderr.strip().split("\n")[:2])]
    rows = [json.loads(x) for x in r.stdout.splitlines() if x.startswith("{")]
    if os.environ.get("SHOW"):
        for i, x in enumerate(rows): print(name, STEPS[i], x["rows"], x["findings"], "|", x["step"], "|", x["backing"], "|", x["note"])
    return name, bad, rows, home, time.time() - t


def judge(rows, home):
    bad = []
    def want(ok, what):
        if not ok: bad.append(what)
    if len(rows) != len(STEPS): return [f"報告が {len(rows)} 件"]
    at = dict(zip(STEPS, rows))
    count = lambda k, what: sum(x.startswith(what + " ") for x in at[k]["rows"])
    want(at["open"]["rows"] == [] and at["open"]["findings"] == 0, "開いただけでは要件も指摘もない")
    want(count("write", "未確認") == 1, "書いただけの要件は未確認")
    want(count("tie", "未実行") == 1, "結び付けただけでは合格にしない")
    want(count("violated", "違反") == 1 and at["violated"]["findings"] == 1, "伏せ字の要件に違反が 1 件")
    want(count("unproven", "違反") == 1 and count("unproven", "未確認") == 1 and at["unproven"]["findings"] == 1, "改行数しか見ないテストは証拠にしない")
    want(count("both", "違反") == 2 and at["both"]["findings"] == 2, "テストを足すと 2 件とも違反")
    want(len(at["compare"]["arena"]) == 3, "3 案を比べる")
    want(count("fixed", "守られている") == 2 and at["fixed"]["backing"] == "Turned", "直すと 2 件とも合格し、裏付けがある")
    want(at["recheck"]["findings"] == 2, "再実行で指摘を増やさない")
    want(count("stale", "要再確認") == 2, "line を編集すると、呼び出し元の要件も要再確認に戻る")
    want(count("recheck", "守られている") == 2, "確かめ直すと戻る")
    root = next(home.glob("demo/*"), None)
    made = list(root.glob("hemostat-reports/diagnosis-*")) if root else []
    want(len(made) == 2, "Markdown と JSON を残す")
    for p in made: want(not LEAK.search(p.read_text()), f"{p.name} に合成の連絡先が残っている")
    return bad


def tool(home, *more):
    root = next(home.glob("demo/*"))
    env = {**os.environ, "HEMOSTAT_HOME": str(home / "cli-home"), "HEMOSTAT_BLOOD": BLOOD}
    r = subprocess.run([TOOL, "diagnose", str(root), "--json", *more], env=env, capture_output=True, text=True, timeout=170)
    return r.returncode, json.loads(r.stdout) if r.stdout.startswith("{") else r.stderr, r.stdout + r.stderr


REPLY = """<require symbol="contacts.log.line" check="test"><text>メールと電話番号を伏せる</text><why>操作ログは多くの人が読むため</why><ref path="src/log.blood">pub fn line(e: Entry) -> str {</ref><ref path="src/log_tests.blood">test "連絡先を伏せて記録する" {</ref><test>連絡先を伏せて記録する</test><compares>1 行全体が、伏せたメールと下 4 桁の電話番号になること</compares><unsure>空のメールアドレスでどうなるかは、テストにありません</unsure></require>
<require symbol="contacts.log.line" check="open"><text>架空の根拠を挙げた要件</text><ref path="src/log.blood">log_password(e)</ref></require>
<require symbol="contacts.log.line" check="powers"><text>ログを作る処理は外部と通信しない</text><why>文字列を作るだけでよいため</why><ref path="src/log.blood">pub fn line(e: Entry) -> str {</ref></require>
<done/>"""


def assist(out, base):
    """AI の案から始める流れと手で書く流れを、固定の応答で比べる。最初の根拠までの操作数、時間、AI を呼んだ回数を返す。"""
    model = base / "model.py"
    model.write_text(f"import sys\nsys.stdin.read()\nopen({str(base / 'calls')!r}, 'a').write('x')\nprint({REPLY!r})\n")
    pick = ["menu 調べる関数を選ぶ", "text log.line", "key enter"]
    link = "click ~結び付ける 連絡先を伏せて記録する"
    flows = {
        "手入力": pick + ["click insp/next", "text メールと電話番号を伏せる", "key enter", link, "key shift+cmd+r"],
        "AI 支援（固定応答）": pick + ["click insp/suggest", "key cmd+y", "key cmd+y", "key shift+cmd+r"],
    }
    res, bad = {}, []
    for i, (name, ops) in enumerate(flows.items()):
        home = base / f"flow{i}"; home.mkdir()
        (home / "settings.json").write_text(json.dumps(dict(dark=True, lang="ja", engine="Command" if i else "Off", port=1234, model="", command=f"python3 {model}", consent=True)))
        (base / "calls").write_text("")
        s = "lang ja\nsize 1440 900\nmenu 外部の報告がないデモを開く\nwait\ntime start\n"
        for o in ops:
            s += o + "\nwait\n"
            if o == "click insp/suggest": s += "fits\nclear\nabsent 架空の根拠\nexpect 下 4 桁\nreport\n" + (f"shot {out}/assist-draft.png\n" if out else "")
        s += "expect 違反の根拠\ntime found\nreport\n" + (f"shot {out}/assist-{i}-found.png\n" if out else "")
        f = home / "s.txt"; f.write_text(s)
        r = subprocess.run([APP, "--at-code", "--script", str(f)], env={**os.environ, "HEMOSTAT_HOME": str(home)}, capture_output=True, text=True, timeout=60)
        rows = [json.loads(x) for x in r.stdout.splitlines() if x.startswith("{")]
        t = {x.split()[0]: int(x.split()[1]) for x in r.stdout.splitlines() if x.endswith(" ms")}
        if r.returncode or not rows or sum(x.startswith("違反") for x in rows[-1]["rows"]) != 1: bad.append(f"{name}: {r.stderr.strip()[:300] or rows[-1:]}"); continue
        if i and (rows[0]["rows"] or len(rows[-1]["rows"]) != 2): bad.append(f"{name}: 採用前の案が判定に入ったか、照合できない案が残った")
        res[name] = {"最初の根拠までの操作": sum(not o.startswith("text") for o in ops), "秒": round((t["found"] - t["start"]) / 1000, 1), "AI の呼び出し": len((base / "calls").read_text())}
    return bad, res


def commands(home):
    """終了値は、守られていて 0、違反か型エラーで 1、入力の誤りで 2。"""
    root = next(home.glob("demo/*"))
    src = root / "src/log.blood"
    good = src.read_text()
    out = []
    def want(ok, what, got): out.append((bool(ok), what, "" if ok else str(got)[:400]))
    code, got, _ = tool(home, "--verify", "--trust", "--strict")
    want(code == 0 and got["counts"]["kept"] == 2, "守られていれば --strict でも 0", (code, got))
    before = sorted((p, p.stat().st_mtime_ns) for p in root.rglob("*") if p.is_file())
    code, got, _ = tool(home)
    want(code == 0 and got["counts"]["kept"] == 0 and before == sorted((p, p.stat().st_mtime_ns) for p in root.rglob("*") if p.is_file()), "読むだけなら実行も書き込みもしない", (code, got))
    code, got, _ = tool(home, "--strict")
    want(code == 1, "確かめていなければ --strict で 1", (code, got))
    src.write_text(good.replace("mask_email(e.email)", "e.email"))
    code, got, text = tool(home, "--verify", "--trust")
    want(code == 1 and got["counts"]["violated"] >= 1 and not LEAK.search(text), "違反があれば 1、連絡先は出さない", (code, got))
    src.write_text(good.replace("-> str {", "-> u64 {", 1))
    code, got, _ = tool(home, "--verify", "--trust")
    want(code == 1 and got["counts"]["kept"] == 0, "型エラーなら 1 で、合格に数えない", (code, got))
    src.write_text(good)
    p = root / ".hemostat/policy.json"
    p.write_text('{"format":1,"rules":[{"id":"no-net","namespace":"contacts.log","denyNeeds":["std.sys.Net"]}]}')
    code, got, _ = tool(home)
    want(code == 0 and got["counts"]["kept"] == 1, "禁止した宣言がなければ 0", (code, got))
    src.write_text(good.replace("pub fn line(e: Entry) -> str {", "pub fn line(e: Entry) -> str needs { std.sys.Net } {"))
    a, b = tool(home), tool(home)
    want(a[0] == 1 and a[1]["counts"]["violated"] == 1 and a[2] == b[2], "禁止した宣言は 1 件で、同じ入力なら同じ結果", a)
    src.write_text(good)
    p.write_text("{")
    code, got, _ = tool(home)
    want(code == 2, "設定が壊れていれば 2", (code, got))
    p.unlink()
    code, got, _ = tool(home, "--verify")
    want(code == 2, "--trust なしの --verify は 2", (code, got))
    # 途中で終わった外部の診断は、手元の判定と混ぜない。
    run = root / "strix_runs/r1"; run.mkdir(parents=True)
    (run / "run.json").write_text('{"status":"stopped"}')
    (run / "vulnerabilities.json").write_text("[]")
    code, got, _ = tool(home, "--verify", "--trust")
    want(code == 0 and got["counts"]["kept"] == 2 and len(got["outside"]) == 1 and got["outside"][0]["finish"] == "Ended early", "中断した外部の診断を別に示す (en)", (code, got))
    code_ja, got_ja, _ = tool(home, "--verify", "--trust", "--lang", "ja")
    want(code_ja == 0 and len(got_ja["outside"]) == 1 and got_ja["outside"][0]["finish"] == "途中で終了", "中断した外部の診断を別に示す (ja)", (code_ja, got_ja))
    shutil.rmtree(root / "strix_runs")
    return out


def main():
    out = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else None
    if out: out.mkdir(parents=True, exist_ok=True)
    base = pathlib.Path(tempfile.mkdtemp(prefix="hemostat-diagnosis-"))
    cases = [(l, t, w, h) for l in ("ja", "en") for t in ("dark", "light") for w, h in ((1024, 700), (1440, 900))]
    if os.environ.get("ONLY"): cases = [c for c in cases if f"{c[0]}-{c[1]}-{c[2]}" in os.environ["ONLY"].split(",")]
    ng, home = False, None
    try:
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            for name, bad, rows, home, secs in ex.map(lambda c: one(c, out, base), cases):
                bad += judge(rows, home)
                ng |= bool(bad)
                print("ok" if not bad else "NG", name, f"{secs:.1f} 秒", "; ".join(bad))
        if ng: return 1
        bad, res = assist(out, base)
        ng |= bool(bad)
        print("NG" if bad else "ok", "手入力と AI 支援", json.dumps(res, ensure_ascii=False), "; ".join(bad))
        for ok, what, got in commands(home):
            print("ok" if ok else "NG", "hemotool:", what, got); ng |= not ok
        if out:
            for p in next(home.glob("demo/*")).glob("hemostat-reports/diagnosis-*"): shutil.copy(p, out)
    finally:
        shutil.rmtree(base, ignore_errors=True)
    return int(ng)


if __name__ == "__main__":
    sys.exit(main())
