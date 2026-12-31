#!/usr/bin/env python3
"""Embed demo/, demo-ja/ and demo-shop/ into core/demo_data.blood and core/range_data.blood. Run after editing either demo."""
import json, pathlib, sys
root = pathlib.Path(__file__).resolve().parent.parent
files = ["package.blood", "README.md", "src/log.blood", "src/log_tests.blood", "src/main.blood",
         "strix_runs/demo-contacts-log/run.json", "strix_runs/demo-contacts-log/vulnerabilities.json"]
extras = [("RECORDED", "recorded.blood.txt"), ("REPORT_TEST", "report_test.blood.txt"),
          ("TYPED", "arena/typed.blood.txt"), ("SPLIT", "arena/split.blood.txt")]
def lit(s):
    out = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t")
    return '"' + out.replace("${", "$${") + '"'
lines = ["/// scripts/embed-demo.py が demo/ と demo-ja/ から生成する。直接編集しない。", "namespace hemo.demo", ""]
for suffix, folder in [("", "demo"), ("_JA", "demo-ja")]:
    lines.append(f"pub const FILES{suffix}: [(str, str); {len(files)}] = [")
    for f in files:
        lines.append(f"    ({lit(f)}, {lit((root / folder / f).read_text())}),")
    lines[-1] = lines[-1].rstrip(",")
    lines += ["]", ""]
    for name, f in extras:
        lines += [f"pub const {name}{suffix}: str = {lit((root / folder / f).read_text())}", ""]
text = "\n".join(lines)
# demo-shop/: ペンテストのデモ。recorded*.json は `hemotool pentest --record` で録った AI の返答。
shop = ["package.blood", "README.md", "src/main.blood", "src/invoices.blood", "src/orders.blood", "src/pages.blood", "src/orders_tests.blood", "src/pages_tests.blood"]
def replies(name): return json.dumps(json.loads((root / "demo-shop" / name).read_text()), ensure_ascii=False, separators=(",", ":"))
more = "\n".join(["/// scripts/embed-demo.py が demo-shop/ から生成する。直接編集しない。", "namespace hemo.range", "", f"pub const FILES: [(str, str); {len(shop)}] = [",
    ",\n".join(f"    ({lit(f)}, {lit((root / 'demo-shop' / f).read_text())})" for f in shop), "]", "",
    f"const REPLIES: str = {lit(replies('recorded.json'))}", "", f"const REPLIES_JA: str = {lit(replies('recorded.ja.json'))}", ""])
outs = [(root / "core/demo_data.blood", text), (root / "core/range_data.blood", more)]
if "--check" in sys.argv:
    old = [p.name for p, t in outs if p.read_text() != t]
    sys.exit(f"out of date: {old}" if old else 0)
for p, t in outs: p.write_text(t)
