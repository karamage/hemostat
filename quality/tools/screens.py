#!/usr/bin/env python3
"""日本語/英語 × 明/暗 × 1024/1440 px でデモと主な画面を通し、収まらない文言がないことを確かめる。 使い方: screens.py [画像の保存先]"""
import concurrent.futures, os, pathlib, shutil, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
APP = os.environ.get("HEMOSTAT_APP", str(ROOT / ".build/hemostat"))
STEPS = [("1-start", "wait"), ("2-before", "key cmd+enter\nwait"), ("3-edit", "key cmd+k"), ("4-proposal", "key enter\nwait"),
         ("5-accepted", "key cmd+y\nkey cmd+n\nkey cmd+y"), ("6-after", "key cmd+enter\nwait"), ("7-confirmed", "key cmd+shift+enter\nkey cmd+4"),
         ("8-export", "key cmd+e"), ("9-ask", "key cmd+l"), ("a-log", "click bot/t3"), ("b-problems", "key cmd+6"), ("c-search", "key shift+cmd+f\ntext email"), ("d-files", "key cmd+2"),
         ("da-access", "key cmd+7"), ("db-mention", "key cmd+l\ntext @log"), ("dc-long", "key esc\nkey cmd+l\nkey cmd+a\ntext この行は @src/log.blood と合わせて見ると、伏せ字はどこで行うのが自然ですか。呼び出し元への影響も教えてください"),
         ("dd-replace", "key cmd+a\nkey back\nkey cmd+0\nkey alt+cmd+f\ntext email\nkey tab\ntext mail"), ("de-carets", "key esc\nkey cmd+d\nkey cmd+d"),
         ("df-rules", "key esc\nkey cmd+r\nkey cmd+8"), ("dg-write", "key cmd+1\nkey cmd+0\nkey alt+cmd+r\ntext 氏名も伏せる\nkey enter"), ("dh-compare", "key alt+cmd+a\nwait"),
         ("e-commands", "key shift+cmd+p"), ("f-settings", "key esc\nkey cmd+,"), ("g-local", "click modal/local"), ("h-external", "click modal/command"), ("i-keys", "key esc\nkey shift+cmd+/"), ("j-end", "key esc\nkey cmd+1")]


def one(case, out, base):
    lang, theme, w, h = case
    name = f"{lang}-{theme}-{w}"
    s = f"lang {lang}\ntheme {theme}\nsize {w} {h}\n"
    for step, keys in STEPS:
        s += f"{keys}\nfits\nclear\n"
        if out: s += f"shot {out}/{name}-{step}.png\n"
    (base / f"{name}.txt").write_text(s)
    r = subprocess.run([APP, "--script", str(base / f"{name}.txt")], env={**os.environ, "HEMOSTAT_HOME": str(base / name)}, capture_output=True, text=True, timeout=170)
    return name, r.returncode, "\n".join(r.stderr.strip().split("\n")[:2])


def main():
    out = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else None
    if out: out.mkdir(parents=True, exist_ok=True)
    base = pathlib.Path(tempfile.mkdtemp(prefix="hemostat-screens-"))
    cases = [(l, t, w, h) for l in ("ja", "en") for t in ("dark", "light") for w, h in ((1024, 700), (1440, 900))]
    try:
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            rows = list(ex.map(lambda c: one(c, out, base), cases))
    finally:
        shutil.rmtree(base, ignore_errors=True)
    for n, code, err in rows: print("ok" if code == 0 else "NG", n, err)
    return any(c for _, c, _ in rows)


if __name__ == "__main__":
    sys.exit(main())
