#!/usr/bin/env python3
"""AI の修正課題 30 件を、Hemostat 本体の台本実行で解く。

  run.py validate              課題自体の確認（元のコードは失敗し、参照解は合格すること）
  run.py eval OUT.json CMD...  CMD をモデルとして実行し、初回提案と修復後の合否を記録する

課題のコードはすべて合成したもの。CMD が外部サービスなら、そのコードは外部へ送られる。
"""
import concurrent.futures, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
APP = os.environ.get("HEMOSTAT_APP", str(ROOT / ".build/hemostat"))


def tasks():
    out = []
    for part in re.split(r"^=== ", (HERE / "tasks.txt").read_text(), flags=re.M)[1:]:
        head, body = part.split("\n", 1)
        name, title, ask = [x.strip() for x in head.split(" | ")]
        code, rest = body.split("--- fix\n")
        fix, tests = rest.split("--- tests\n")
        out.append(dict(name=name, title=title, ask=ask, code=code, fix=fix, tests=tests))
    return out


def head(t):
    return f"/// {t['title']}\nnamespace {t['name']}\n\n"


def validate():
    ts = tasks()
    assert len(ts) == 30, len(ts)
    with tempfile.TemporaryDirectory() as d:
        def one(kind):
            p = pathlib.Path(d) / kind
            (p / "src").mkdir(parents=True)
            (p / "package.blood").write_text('Package { name: "tasks" }\n')
            for t in ts:
                (p / f"src/{t['name']}.blood").write_text(head(t) + t[kind])
                (p / f"src/{t['name']}_tests.blood").write_text(f"namespace {t['name']}\n\n" + t["tests"])
            r = subprocess.run([str(ROOT / "scripts/blood.sh"), "--db", f"{d}/db-{kind}", "--json", "test"], cwd=p, capture_output=True, text=True)
            return r.stdout[r.stdout.find("{"):], r.stderr
        with concurrent.futures.ThreadPoolExecutor(2) as ex:
            (a, ae), (b, be) = ex.map(one, ["code", "fix"])
        bad = []
        for kind, raw, err in (("code", a, ae), ("fix", b, be)):
            try:
                doc = json.loads(raw)
            except ValueError:
                print(kind, raw[:3000], err[:3000]); return 1
            if not doc.get("choices"):
                print(kind, json.dumps(doc, ensure_ascii=False)[:4000]); return 1
            for t in ts:
                mine = [c for c in doc["choices"] if c["name"].startswith(t["name"] + ".")]
                failed = [c["name"] for c in mine if c["observation"]["stop"] != "Complete"]
                if not mine or (kind == "code") != bool(failed):
                    bad.append(f"{t['name']} ({kind}): {len(mine)} 件中 {failed}")
        print("\n".join(bad) if bad else "30 件: 元のコードは失敗し、参照解は合格")
        return 1 if bad else 0


def solve(t, command, base):
    p = base / t["name"]
    run = p / "strix_runs/r1"
    (p / "src").mkdir(parents=True)
    run.mkdir(parents=True)
    src = head(t) + t["code"]
    tests = f"namespace {t['name']}\n\n" + t["tests"]
    (p / "package.blood").write_text('Package { name: "task" }\n')
    (p / f"src/{t['name']}.blood").write_text(src)
    (p / f"src/{t['name']}_tests.blood").write_text(tests)
    (run / "run.json").write_text('{"status":"completed"}')
    (run / "vulnerabilities.json").write_text(json.dumps([{
        "id": "v1", "title": t["title"], "severity": "medium", "description": t["title"],
        "code_locations": [{"file": f"src/{t['name']}.blood", "start_line": 4, "end_line": len(src.split("\n")) - 1}]}], ensure_ascii=False))
    home = base / (t["name"] + ".home")
    home.mkdir()
    (home / "settings.json").write_text(json.dumps(dict(dark=True, engine="Command", port=1234, model="", command=command, consent=True)))
    script = base / (t["name"] + ".txt")
    script.write_text(f"trust\nimport {p}\nkey esc\nkey cmd+enter\nwait\nkey cmd+k\ntext {t['ask']}\nkey enter\nwait\nreport\nkey cmd+shift+y\nkey cmd+enter\nwait\nreport\n")
    began = time.time()
    r = subprocess.run([APP, "--script", str(script), str(p)], env={**os.environ, "HEMOSTAT_HOME": str(home)}, capture_output=True, text=True, timeout=600)
    lines = [json.loads(x) for x in r.stdout.splitlines() if x.startswith("{")]
    out = dict(name=t["name"], seconds=round(time.time() - began, 1), exit=r.returncode)
    if len(lines) == 2:
        out.update(first=lines[0]["proposed"] and lines[0]["trial"] == "Passed" and lines[0]["round"] == 0,
                   repaired=lines[0]["proposed"] and lines[0]["trial"] == "Passed", after=lines[1]["after"] == "Passed",
                   round=lines[0]["round"], note=lines[0]["note"], problems=lines[0]["problems"], code=lines[0]["code"])
    else:
        out.update(first=False, repaired=False, after=False, note=(r.stderr or r.stdout)[-600:])
    out["tests_untouched"] = (p / f"src/{t['name']}_tests.blood").read_text() == tests
    out["disk_untouched"] = (p / f"src/{t['name']}.blood").read_text() == src
    return out


def evaluate(path, command):
    ts = tasks()
    only = os.environ.get("ONLY")
    if only:
        ts = [t for t in ts if t["name"] in only.split(",")]
    base = pathlib.Path(tempfile.mkdtemp(prefix="hemostat-ai-"))
    try:
        with concurrent.futures.ThreadPoolExecutor(int(os.environ.get("JOBS", "4"))) as ex:
            rows = list(ex.map(lambda t: solve(t, command, base), ts))
    finally:
        shutil.rmtree(base, ignore_errors=True)
    total = {k: sum(bool(r[k]) for r in rows) for k in ("first", "repaired", "after", "tests_untouched", "disk_untouched")}
    pathlib.Path(path).write_text(json.dumps(dict(command=command, count=len(rows), total=total, rows=rows), ensure_ascii=False, indent=1) + "\n")
    print(len(rows), total)
    for r in rows:
        if not r["first"]:
            print("-", r["name"], r.get("round"), r.get("note"), r.get("problems"))
    return 0


if __name__ == "__main__":
    sys.exit(validate() if sys.argv[1] == "validate" else evaluate(sys.argv[2], " ".join(sys.argv[3:])))
