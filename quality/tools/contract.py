#!/usr/bin/env python3
"""同梱デモで、要件・関数の上の注釈・修正案の比較を最後まで通す。日英 × 明暗 × 1024/1440 px を並行に動かす。AI は使わない。

案を採用するまで書かないこと、テストのない要件を合格に数えないこと、比べた値、直した後に要件が残ること、
関わる関数を変えたときだけ要再確認になること、同じ要件を hemotool でも確かめられることを見る。
使い方: contract.py [画像の保存先]
"""
import concurrent.futures, json, os, pathlib, shutil, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
APP = os.environ.get("HEMOSTAT_APP", str(ROOT / ".build/hemostat"))
TOOL = os.environ.get("HEMOTOOL", str(ROOT / ".build/hemotool"))
BLOOD = os.environ.get("HEMOSTAT_BLOOD", str(ROOT / ".toolchain/blood-0.0.27/blood"))


def one(case, out, base):
    lang, theme, w, h = case
    name = f"{lang}-{theme}-{w}"
    home = base / name
    n = [0]

    def step(what, keys):
        n[0] += 1
        s = keys.replace(";", "\n") + "\nwait\nfits\nclear\nreport\n"
        return s + (f"shot {out}/{name}-{n[0]:02}-{what}.png\n" if out else "")

    nxt = "click top/step" if w < 1200 else "click insp/next"
    s = f"lang {lang}\ntheme {theme}\nsize {w} {h}\nwait\n"
    s += step("suggest", "key cmd+r")
    s += step("adopt", "key cmd+y;key cmd+y;key cmd+y;key cmd+y;key cmd+8")
    s += step("before", "key cmd+enter")
    s += step("test", nxt)
    s += step("test-kept", "key cmd+0;key shift+cmd+y;wait;" + nxt)
    s += step("compare", "key alt+cmd+a")
    s += step("pick", nxt)
    s += step("fix", "key cmd+0;key shift+cmd+y;key cmd+enter")
    s += step("confirm", "key shift+cmd+enter;key cmd+8")
    s += step("stale", "goto src/log.blood 17;key end;key enter;text out.push(\"\")")
    s += step("recheck", "key shift+cmd+r")
    s += step("record", "key alt+cmd+s;wait;key cmd+e")
    f = base / f"{name}.txt"
    f.write_text(s)
    r = subprocess.run([APP, "--at-code", "--script", str(f)], env={**os.environ, "HEMOSTAT_HOME": str(home)}, capture_output=True, text=True, timeout=170)
    bad = [] if r.returncode == 0 else ["\n".join(r.stderr.strip().split("\n")[:2])]
    rows = [json.loads(x) for x in r.stdout.splitlines() if x.startswith("{")]
    if os.environ.get("SHOW"):
        for i, x in enumerate(rows): print(name, i + 1, x["clauses"], x["arena"], x["lens"], x.get("after"))
    return name, bad, rows, home


def judge(rows, home):
    bad = []
    count = lambda i, what: sum(c.startswith(what) for c in rows[i]["clauses"])
    def want(ok, what):
        if not ok: bad.append(what)
    if len(rows) != 12: return [f"報告が {len(rows)} 件"]
    want(rows[0]["clauses"] == [], "案は、採用するまで要件にしない")
    want(len(rows[1]["clauses"]) == 4, "4 件を採用")
    want(count(2, "違反") == 1 and count(2, "守られている") == 2 and count(2, "未確認") == 1, "直す前の状態")
    want(count(4, "未確認") == 0 and count(4, "違反") == 2, "テストを採用すると、未確認ではなくなる")
    arena = rows[5]["arena"]
    want(len(arena) == 3 and "4/0" in arena[0] and "4/0" in arena[1] and not arena[2].endswith("/0"), "比べた 3 案の実測")
    want(count(7, "守られている") == 4, "直した後は 4 件とも守られている")
    want(count(8, "守られている") == 4, "確認済みにしても残る")
    want(count(9, "要再確認") == 1 and count(9, "守られている") == 3, "変えた関数の要件だけが要再確認になる")
    want(count(10, "守られている") == 4, "確かめ直すと戻る")
    root = next(home.glob("demo/*"), home / "demo/contacts")
    files = list((root / ".hemostat/contract").glob("*.json"))
    want(len(files) == 4, "要件を 1 件 1 ファイルで残す")
    return bad


def tool(home, *more):
    env = {**os.environ, "HEMOSTAT_HOME": str(home / "cli-home"), "HEMOSTAT_BLOOD": BLOOD}
    r = subprocess.run([TOOL, "contract", str(home / "demo/contacts"), "--trust", "--json", *more], env=env, capture_output=True, text=True, timeout=170)
    return r.returncode, json.loads(r.stdout) if r.stdout.startswith("{") else r.stderr


def main():
    out = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else None
    if out: out.mkdir(parents=True, exist_ok=True)
    base = pathlib.Path(tempfile.mkdtemp(prefix="hemostat-contract-"))
    cases = [(l, t, w, h) for l in ("ja", "en") for t in ("dark", "light") for w, h in ((1024, 700), (1440, 900))]
    if os.environ.get("ONLY"): cases = [c for c in cases if f"{c[0]}-{c[1]}-{c[2]}" in os.environ["ONLY"]]
    ng = False
    try:
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            for name, bad, rows, home in ex.map(lambda c: one(c, out, base), cases):
                bad += judge(rows, home)
                ng |= bool(bad)
                print("ok" if not bad else "NG", name, "; ".join(bad))
        code, got = tool(home)
        ok = code == 0 and isinstance(got, dict) and got["held"] == 4
        print("ok" if ok else "NG", "hemotool: 守られていれば 0", "" if ok else (code, got)); ng |= not ok
        # 直した行を元に戻すと、不合格になる。
        src = home / "demo/contacts/src/log.blood"
        src.write_text(src.read_text().replace("mask_email(e.email)", "e.email"))
        code, got = tool(home)
        ok = code == 1 and isinstance(got, dict) and got["bad"] >= 1
        print("ok" if ok else "NG", "hemotool: 違反があれば 1", "" if ok else (code, got)); ng |= not ok
    finally:
        shutil.rmtree(base, ignore_errors=True)
    return ng


if __name__ == "__main__":
    sys.exit(main())
