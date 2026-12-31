#!/usr/bin/env python3
"""demo/ の内容を core/demo_data.blood に埋め込む。demo/ を変えたら実行する。"""
import pathlib, sys
root = pathlib.Path(__file__).resolve().parent.parent
files = ["package.blood", "README.md", "src/log.blood", "src/log_tests.blood", "src/main.blood",
         "strix_runs/demo-contacts-log/run.json", "strix_runs/demo-contacts-log/vulnerabilities.json"]
def lit(s):
    out = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t")
    return '"' + out.replace("${", "$${") + '"'
lines = ["/// scripts/embed-demo.py が demo/ から生成する。直接編集しない。", "namespace hemo.demo", ""]
lines.append(f"pub const FILES: [(str, str); {len(files)}] = [")
for f in files:
    lines.append(f"    ({lit(f)}, {lit((root / 'demo' / f).read_text())}),")
lines[-1] = lines[-1].rstrip(",")
lines += ["]", ""]
for name, f in [("RECORDED", "recorded.blood.txt"), ("REPORT_TEST", "report_test.blood.txt"), ("TYPED", "arena/typed.blood.txt"), ("SPLIT", "arena/split.blood.txt")]:
    lines += [f"pub const {name}: str = {lit((root / 'demo' / f).read_text())}", ""]
text = "\n".join(lines)
out = root / "core/demo_data.blood"
if "--check" in sys.argv:
    sys.exit(0 if out.read_text() == text else "core/demo_data.blood が古くなっています")
out.write_text(text)
