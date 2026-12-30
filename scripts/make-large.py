#!/usr/bin/env python3
"""性能測定用の合成プロジェクト（1 万行の Blood と指摘 1,000 件）を作る。"""
import json, pathlib, sys

root = pathlib.Path(sys.argv[1])
(root / "src").mkdir(parents=True, exist_ok=True)
run = root / "strix_runs" / "large"
run.mkdir(parents=True, exist_ok=True)
(root / "package.blood").write_text('Package { name: "large", entry: "large.main" }\n')
lines = ["/// 性能測定用の合成コード。", "namespace large", "", "pub fn main() {}", ""]
i = 0
while len(lines) < 9995:
    lines += [f"/// 値 {i} を整える。日本語の注釈を含む。", f"pub fn step_{i}(a: u64, name: str) -> str {{",
              f"    let total = a * {i % 97 + 1} + {i}", '    let label = "名前=${name} 合計=${total}"',
              "    if total > 1000 { return label.clone() }", "    label", "}", ""]
    i += 1
(root / "src" / "large.blood").write_text("\n".join(lines) + "\n")
found = []
for n in range(1000):
    at = 6 + (n * 7 % i) * 8 + 4
    found.append({"id": f"vuln-{n:04}", "title": f"合成した指摘 {n}: 入力の確認が足りない", "severity": ["low", "medium", "high", "critical"][n % 4],
                  "description": "性能測定のために合成した説明文です。" * 6, "impact": "影響の説明です。" * 8, "cwe": "CWE-20",
                  "code_locations": [{"file": "src/large.blood", "start_line": at, "end_line": at}]})
(run / "vulnerabilities.json").write_text(json.dumps(found, ensure_ascii=False))
(run / "run.json").write_text(json.dumps({"status": "completed", "start_time": "2026-12-01T00:00:00Z"}))
