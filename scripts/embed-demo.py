#!/usr/bin/env python3
"""Embed demo/ (English) and demo-ja/ (Japanese) into core/demo_data.blood. Run after editing either demo."""
import pathlib, sys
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
out = root / "core/demo_data.blood"
if "--check" in sys.argv:
    sys.exit(0 if out.read_text() == text else "core/demo_data.blood is out of date")
out.write_text(text)
