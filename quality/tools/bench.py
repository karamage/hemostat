#!/usr/bin/env python3
"""1 万行・指摘 1,000 件で入力 200 回と選択 100 回を測り、デモの通し 5 回の処理時間も測る。 使い方: bench.py [結果.json]"""
import json, os, pathlib, platform, shutil, statistics, subprocess, sys, tempfile, time

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
APP = os.environ.get("HEMOSTAT_APP", str(ROOT / ".build/hemostat"))
MODEL = subprocess.check_output(["/usr/sbin/sysctl", "-n", "hw.model"], text=True).strip()
DEMO = "lang ja\nkey cmd+enter\nwait\nexpect テスト 2 / 3 件合格\nkey cmd+k\nkey enter\nwait\nkey cmd+y\nkey cmd+n\nkey cmd+y\nkey cmd+enter\nwait\nexpect テスト 3 / 3 件合格\nkey cmd+shift+enter\nkey cmd+e\nexpect 確認済み\n"


def spread(v):
    v = sorted(v)
    return {"n": len(v), "p50": round(v[len(v) // 2] / 1000, 1), "p95": round(v[int(len(v) * 0.95) - 1] / 1000, 1), "max": round(v[-1] / 1000, 1)}


with tempfile.TemporaryDirectory() as t:
    t = pathlib.Path(t)
    subprocess.run([sys.executable, str(ROOT / "scripts/make-large.py"), str(t / "large")], check=True, stdout=subprocess.DEVNULL)
    (t / "open.txt").write_text(f"lang ja\nimport {t}/large/strix_runs/large\nwait\nkey enter\nsleep 200\n")
    env = {**os.environ, "HEMOSTAT_HOME": str(t / "home")}
    subprocess.run([APP, "--at-code", "--script", str(t / "open.txt"), str(t / "large")], env=env, check=True, timeout=60)
    subprocess.run([APP, "--at-code", "--bench", str(t / "out.json"), str(t / "large")], env=env, check=True, timeout=60)
    d = json.loads((t / "out.json").read_text())
    # 呼び出しの多い実物として、Hemostat 自身のソースの写しでも測る。
    for d2 in ("app", "core", "cli"): shutil.copytree(ROOT / d2, t / "own" / d2)
    for f in ROOT.glob("*.blood"): shutil.copy(f, t / "own")
    (t / "own.txt").write_text("lang ja\nwait\nkey cmd+p\ntext core/session.blood\nkey enter\nwait\nexpect session.blood\n")
    env = {**os.environ, "HEMOSTAT_HOME": str(t / "own-home")}
    subprocess.run([APP, "--at-code", "--script", str(t / "own.txt"), str(t / "own")], env=env, check=True, timeout=60)
    subprocess.run([APP, "--at-code", "--bench", str(t / "own.json"), str(t / "own")], env=env, check=True, timeout=60)
    o = json.loads((t / "own.json").read_text())
    own = {"lines": o["lines"], "typing_ms": spread(o["diag_typing_us"]), "pause_ms": spread(o["diag_pause_us"])}
    (t / "demo.txt").write_text(DEMO)
    demo = []
    for i in range(5):
        a = time.time()
        subprocess.run([APP, "--at-code", "--script", str(t / "demo.txt")], env={**os.environ, "HEMOSTAT_HOME": str(t / f"demo{i}")}, check=True, timeout=60)
        demo.append(round(time.time() - a, 2))
r = {"lines": d["lines"], "findings": d["findings"], "typing_ms": spread(d["typing_us"]), "select_ms": spread(d["select_us"]), "pause_ms": spread(d["pause_us"]),
     "diagnosis": {"typing_ms": spread(d["diag_typing_us"]), "pause_ms": spread(d["diag_pause_us"])}, "own_source": own,
     "demo_script_s": {"runs": demo, "median": statistics.median(demo)}, "machine": f"{MODEL} macOS {platform.mac_ver()[0]}"}
ok = d["lines"] >= 9990 and d["findings"] == 1000 and r["typing_ms"]["n"] == 200 and r["typing_ms"]["p95"] <= 32 and r["select_ms"]["max"] <= 100 and r["diagnosis"]["typing_ms"]["p95"] <= 32
print(json.dumps(r, ensure_ascii=False)); print("ok" if ok else "基準に届いていません")
if len(sys.argv) > 1: pathlib.Path(sys.argv[1]).write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n")
sys.exit(0 if ok else 1)
