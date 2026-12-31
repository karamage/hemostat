#!/usr/bin/env python3
"""AI の修正課題 30 件を、Hemostat 本体の台本実行で解く。

  run.py validate              課題自体の確認（元のコードは失敗し、参照解は合格すること）
  run.py auto OUT.json CMD...  落ちるテストを隠して「自動で直す」を実行し、隠したテストで採点する
  run.py contract OUT.json CMD...  要件の案、修正案の比較、採用、検証までを通す
  run.py diagnose OUT.json CMD...  外部の報告がないデモの 3 関数で、要件の案だけを 1 回ずつ頼む。根拠の正しさは人が採点する
  run.py eval OUT.json CMD...  CMD をモデルとして実行し、初回提案と修復後の合否を記録する

課題のコードはすべて合成したもの。CMD が外部サービスなら、そのコードは外部へ送られる。
"""
import concurrent.futures, json, os, pathlib, re, shlex, shutil, subprocess, sys, tempfile, time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
APP = os.environ.get("HEMOSTAT_APP", str(ROOT / ".build/hemostat"))
DEFAULT_CLAUDE = "claude -p --model haiku --tools '' --setting-sources '' --strict-mcp-config --no-session-persistence --system-prompt 'Follow the instructions in the input exactly.'"


def normalize_command(command):
    """未指定時は haiku の軽量コマンドを使い、claude に抜けた軽量オプションを補う。"""
    command = (command or "").strip()
    if not command:
        return DEFAULT_CLAUDE
    parts = shlex.split(command)
    if not parts or pathlib.Path(parts[0]).name != "claude":
        return command
    def has_flag(*names):
        return any(p in names or any(p.startswith(n + "=") for n in names) for p in parts[1:])
    if not has_flag("--model"):
        parts += ["--model", "haiku"]
    if not has_flag("--tools"):
        parts += ["--tools", ""]
    if not has_flag("--setting-sources"):
        parts += ["--setting-sources", ""]
    if "--strict-mcp-config" not in parts[1:]:
        parts.append("--strict-mcp-config")
    if "--no-session-persistence" not in parts[1:]:
        parts.append("--no-session-persistence")
    if not has_flag("--system-prompt", "--append-system-prompt", "--system-prompt-file"):
        parts += ["--system-prompt", "Follow the instructions in the input exactly."]
    return shlex.join(parts)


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


def split(t):
    """テストを、元のコードで通るものと落ちるものに分ける。落ちるものは画面にもモデルにも見せない。"""
    parts = re.split(r'(?m)^(?=test ")', t["tests"])
    helpers, cases = parts[0], parts[1:]
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d)
        (p / "package.blood").write_text('Package { name: "tasks" }\n')
        (p / "a.blood").write_text(head(t) + t["code"])
        (p / "a_tests.blood").write_text(f"namespace {t['name']}\n\n" + t["tests"])
        r = subprocess.run([str(ROOT / "scripts/blood.sh"), "--db", f"{d}/db", "--json", "test"], cwd=p, capture_output=True, text=True)
    good = {c["name"].split(".", 1)[1] for c in json.loads(r.stdout[r.stdout.find("{"):])["choices"] if c["observation"]["stop"] == "Complete"}
    keep = [c for c in cases if re.match(r'test "((?:[^"\\\\]|\\\\.)*)"', c).group(1) in good]
    return helpers + "".join(keep)


def grade(t, code):
    """できあがったコードを、隠していた元のテストで採点する。"""
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d)
        (p / "package.blood").write_text('Package { name: "tasks" }\n')
        (p / "a.blood").write_text(code)
        (p / "a_tests.blood").write_text(f"namespace {t['name']}\n\n" + t["tests"])
        r = subprocess.run([str(ROOT / "scripts/blood.sh"), "--db", f"{d}/db", "--json", "test"], cwd=p, capture_output=True, text=True)
        return r.returncode == 0 and '"ok":true' in r.stdout.replace(" ", ""), r.stdout[-700:]


def auto(t, command, base):
    """「この指摘を自動で直す」を押し、出てきた変更をすべて採用する。人の判断は採用だけ。"""
    p, home = base / t["name"], base / (t["name"] + ".home")
    run = p / "strix_runs/r1"
    (p / "src").mkdir(parents=True); run.mkdir(parents=True); home.mkdir()
    src, tests = head(t) + t["code"], f"namespace {t['name']}\n\n" + split(t)
    (p / "package.blood").write_text('Package { name: "task" }\n')
    (p / f"src/{t['name']}.blood").write_text(src)
    (p / f"src/{t['name']}_tests.blood").write_text(tests)
    (run / "run.json").write_text('{"status":"completed"}')
    (run / "vulnerabilities.json").write_text(json.dumps([{
        "id": "v1", "title": t["title"], "severity": "medium", "description": f"{t['title']}。{t['ask']}",
        "code_locations": [{"file": f"src/{t['name']}.blood", "start_line": 4, "end_line": len(src.split("\n")) - 1}]}], ensure_ascii=False))
    (home / "settings.json").write_text(json.dumps(dict(dark=True, engine="Command", port=1234, model="", command=command, consent=True)))
    script = base / (t["name"] + ".txt")
    script.write_text(f"trust\nimport {p}\nkey esc\nkey cmd+alt+enter\nwait\nreport\nkey cmd+shift+y\nwait\nreport\nkey cmd+shift+y\nwait\nreport\n")
    began = time.time()
    r = subprocess.run([APP, "--at-code", "--script", str(script), str(p)], env={**os.environ, "HEMOSTAT_HOME": str(home)}, capture_output=True, text=True, timeout=900)
    lines = [json.loads(x) for x in r.stdout.splitlines() if x.startswith("{")]
    out = dict(name=t["name"], seconds=round(time.time() - began, 1), exit=r.returncode, reproduced=False, fixed=False, proven=False, hidden=False)
    if len(lines) == 3:
        a, b, c = lines
        out.update(reproduced=a["is_test"] and a["verdict"] == "Reproduced", fixed=not b["is_test"] and b["trial"] == "Passed", proven=c["proven"] > 0 and c["after"] == "Passed",
                   rounds=[a["round"], b["round"]], notes=[x["note"] for x in lines], problems=[x["problems"] for x in lines], tests=a["code"], code=c["code"])
        if not c["is_test"] and c["code"]:
            out["hidden"], why = grade(t, c["code"])
            if not out["hidden"]: out["why"] = why
    else:
        out["notes"] = [(r.stderr or r.stdout)[-600:]]
    out["disk_untouched"] = (p / f"src/{t['name']}.blood").read_text() == src and (p / f"src/{t['name']}_tests.blood").read_text() == tests
    return out


def contract(t, command, base):
    """要件の案をすべて採用し、3 つの修正案を比べ、条件を満たした最小の案を採用して検証する。"""
    p, home = base / t["name"], base / (t["name"] + ".home")
    run = p / "strix_runs/r1"
    (p / "src").mkdir(parents=True); run.mkdir(parents=True); home.mkdir()
    src, tests = head(t) + t["code"], f"namespace {t['name']}\n\n" + t["tests"]
    (p / "package.blood").write_text('Package { name: "task" }\n')
    (p / f"src/{t['name']}.blood").write_text(src)
    (p / f"src/{t['name']}_tests.blood").write_text(tests)
    (run / "run.json").write_text('{"status":"completed"}')
    (run / "vulnerabilities.json").write_text(json.dumps([{
        "id": "v1", "title": t["title"], "severity": "medium", "description": f"{t['title']}。{t['ask']}",
        "code_locations": [{"file": f"src/{t['name']}.blood", "start_line": 4, "end_line": len(src.split("\n")) - 1}]}], ensure_ascii=False))
    (home / "settings.json").write_text(json.dumps(dict(dark=True, engine="Command", port=1234, model="", command=command, consent=True)))
    script = base / (t["name"] + ".txt")
    script.write_text(f"trust\nimport {p}\nkey esc\nkey cmd+enter\nwait\nkey cmd+r\nwait\nreport\n" + "key cmd+y\n" * 5 +
                      "wait\nreport\nkey alt+cmd+a\nwait\nreport\npick\nwait\nkey cmd+shift+y\nkey cmd+enter\nwait\nreport\n")
    began = time.time()
    r = subprocess.run([APP, "--at-code", "--script", str(script), str(p)], env={**os.environ, "HEMOSTAT_HOME": str(home)}, capture_output=True, text=True, timeout=900)
    lines = [json.loads(x) for x in r.stdout.splitlines() if x.startswith("{")]
    out = dict(name=t["name"], seconds=round(time.time() - began, 1), exit=r.returncode, asked=False, linked=False, three=False, clean=False, after=False, upheld=False)
    if len(lines) == 4:
        rules, arena, end = lines[1]["clauses"], lines[2]["arena"], lines[3]
        tested = [c for c in rules if not c.startswith("未確認")]
        out.update(asked=lines[0]["clauses"] == [] and len(rules) >= 1, linked=len(tested) >= 1, three=len(arena) == 3 and sum(":Passed:" in a for a in arena) >= 2,
                   clean=any(":Passed:" in a and a.split(":")[3].endswith("/0") for a in arena), after=end["after"] == "Passed",
                   upheld=not any(c.startswith(("違反", "対象が")) for c in end["clauses"]) and sum(c.startswith("守られている") for c in end["clauses"]) >= 1,
                   rules=rules, arena=arena, end=end["clauses"], notes=[x["note"] for x in lines], code=end["code"])
    else:
        out["notes"] = [(r.stderr or r.stdout)[-600:]]
    out["disk_untouched"] = (p / f"src/{t['name']}.blood").read_text() == src and (p / f"src/{t['name']}_tests.blood").read_text() == tests
    return out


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
    r = subprocess.run([APP, "--at-code", "--script", str(script), str(p)], env={**os.environ, "HEMOSTAT_HOME": str(home)}, capture_output=True, text=True, timeout=600)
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


def evaluate(path, command, work=None, keys=("first", "repaired", "after", "tests_untouched", "disk_untouched")):
    work = work or solve
    command = normalize_command(command)
    ts = tasks()
    only = os.environ.get("ONLY")
    if only:
        ts = [t for t in ts if t["name"] in only.split(",")]
    limit = os.environ.get("LIMIT")
    if limit:
        ts = ts[:int(limit)]
    base = pathlib.Path(tempfile.mkdtemp(prefix="hemostat-ai-"))
    try:
        with concurrent.futures.ThreadPoolExecutor(int(os.environ.get("JOBS", "2"))) as ex:
            rows = list(ex.map(lambda t: work(t, command, base), ts))
    finally:
        shutil.rmtree(base, ignore_errors=True)
    total = {k: sum(bool(r[k]) for r in rows) for k in keys}
    pathlib.Path(path).write_text(json.dumps(dict(command=command, count=len(rows), total=total, rows=rows), ensure_ascii=False, indent=1) + "\n")
    print(len(rows), total)
    for r in rows:
        if not all(r[k] for k in keys):
            print("-", r["name"], r.get("round", r.get("rounds")), r.get("note", r.get("notes")), str(r.get("problems"))[:600])
    return 0


def diagnose(path, command):
    """外部の報告がないデモで、関数ごとに要件の案を 1 回だけ頼む。採用も実行もしない。"""
    command = normalize_command(command)
    base = pathlib.Path(tempfile.mkdtemp(prefix="hemostat-ai-"))

    def ask(name):
        home = base / name; home.mkdir()
        (home / "settings.json").write_text(json.dumps(dict(dark=True, lang="ja", engine="Command", port=1234, model="", command=command, consent=True)))
        f = home / "s.txt"
        f.write_text(f"lang ja\nsize 1440 900\nmenu 外部の報告がないデモを開く\nwait\nmenu 調べる関数を選ぶ\ntext {name}\nkey enter\nwait\nclick insp/suggest\nwait\nreport\n")
        t = time.time()
        r = subprocess.run([APP, "--at-code", "--script", str(f)], env={**os.environ, "HEMOSTAT_HOME": str(home)}, capture_output=True, text=True, timeout=200)
        got = [json.loads(x) for x in r.stdout.splitlines() if x.startswith("{")]
        return dict(function=name, seconds=round(time.time() - t, 1), drafts=got[-1]["drafts"] if got else [], note=got[-1]["note"] if got else r.stderr[:400])

    try:
        with concurrent.futures.ThreadPoolExecutor(3) as ex:
            rows = list(ex.map(ask, ["contacts.log.line", "contacts.log.report", "contacts.main"]))
    finally:
        shutil.rmtree(base, ignore_errors=True)
    pathlib.Path(path).write_text(json.dumps(dict(command=command, blood="v0.0.27", graded="未採点", rows=rows), ensure_ascii=False, indent=1) + "\n")
    for r in rows: print(r["function"], r["seconds"], "秒", r["note"]); [print("  -", d) for d in r["drafts"]]
    return 0


if __name__ == "__main__":
    if sys.argv[1] == "diagnose":
        sys.exit(diagnose(sys.argv[2], " ".join(sys.argv[3:])))
    if sys.argv[1] == "validate":
        sys.exit(validate())
    if sys.argv[1] == "contract":
        sys.exit(evaluate(sys.argv[2], " ".join(sys.argv[3:]), contract, ("asked", "linked", "three", "clean", "after", "upheld", "disk_untouched")))
    if sys.argv[1] == "auto":
        sys.exit(evaluate(sys.argv[2], " ".join(sys.argv[3:]), auto, ("reproduced", "fixed", "proven", "hidden", "disk_untouched")))
    sys.exit(evaluate(sys.argv[2], " ".join(sys.argv[3:])))
