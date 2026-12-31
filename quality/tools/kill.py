#!/usr/bin/env python3
"""実プロセスを操作の途中で kill -9 し、開き直して編集が残ることを確かめる。 使い方: kill.py [件数] [開始の種]

同じ台本を最後まで流した記録と比べるため、強制終了した時点の「最後に終わった操作」か「その次の操作」の状態だけを合格とする。
"""
import concurrent.futures, json, os, pathlib, random, shutil, signal, subprocess, sys, tempfile, time

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
APP = os.environ.get("HEMOSTAT_APP", str(ROOT / ".build/hemostat"))
KNOWN = {"package.blood", "README.md", "src", "strix_runs", "hemostat-reports"}


def script(seed):
    r = random.Random(seed)
    out = ["key cmd+0", "key cmd+k", "text x", "key enter", "key cmd+.", "dump", "key end", "dump"]
    for n in range(24):
        k = r.choice(["text", "text", "text", "multi", "accept", "reject", "revert", "save", "outside", "undo", "verify", "move"])
        out += {
            "text": [f"text «{n}»", "key end"], "multi": [f"text 行{n}👩‍💻", "key end", "dump", "key enter", "key end"], "accept": ["key cmd+y"], "reject": ["key cmd+n"],
            "revert": ["key alt+cmd+z"], "save": ["key cmd+s"], "outside": [f"outside // 外部 {n}"], "undo": ["key cmd+z"],
            "verify": ["key cmd+enter", "sleep 30", "key cmd+0"], "move": ["key up", "key end"],
        }[k]
        out.append("dump")
    return "\n".join(out) + "\n"


def run(home, text, stop_after=None):
    path = home.with_suffix(".txt")
    path.write_text(text)
    p = subprocess.Popen([APP, "--at-code", "--script", str(path)], env={**os.environ, "HEMOSTAT_HOME": str(home)}, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    if stop_after is not None:
        seen = b""
        count, extra = stop_after
        while seen.count(b"\n") < count:
            c = os.read(p.stdout.fileno(), 65536)
            if not c:
                break
            seen += c
        time.sleep(extra)
        p.send_signal(signal.SIGKILL)
        out = seen + p.stdout.read()
        p.wait()
        # 残った子（検証中の blood）も、この試験が起動したものだけを片付ける。
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
    else:
        out, _ = p.communicate(timeout=120)
    lines = out.decode("utf-8", "replace").split("\n")[:-1]
    return p.returncode, [json.loads(x) for x in lines if x.startswith("[") and x.endswith("]")]


def one(seed, base):
    r = random.Random(seed * 7919)
    text = script(seed)
    a, b = base / f"{seed}-whole", base / f"{seed}-cut"
    a.mkdir(); b.mkdir()
    (base / f"{seed}-canary").write_text("untouched")
    code, whole = run(a, text)
    if code != 0 or len(whole) != text.count("dump\n"):
        return seed, f"台本が最後まで動きません ({code}, {len(whole)})"
    _, cut = run(b, text, (r.randint(1, text.count("dump\n") - 1), r.random() * 0.03))
    k = len(cut)
    if cut != whole[:k]:
        return seed, "途中までの状態が一致しません"
    disk = (b / "demo/contacts/src/log.blood").read_text()
    code, back = run(b, "dump\n")
    if code != 0 or len(back) != 1:
        return seed, f"開き直せません ({code})"
    near = whole[k - 1:k + 1]
    if back[0][0] not in [x[0] for x in near]:
        # 最後に終わった操作か、その次の操作（取り消しなど）の後に未保存の編集がなければ、
        # 開き直したときに外部の変更を読むのが正しい。編集が残る時点で終了した場合は、これに当たらない。
        clean = any(x[0] in [y[1] for y in whole[:k]] for x in near)
        if not (clean and back[0][0] == disk):
            return seed, f"編集が失われました (操作 {k})"
    if disk not in [x[1] for x in near] or back[0][1] != disk:
        return seed, f"ファイルが意図せず書き換わりました (操作 {k})"
    if {x.name for x in (b / "demo/contacts").iterdir()} - KNOWN or (base / f"{seed}-canary").read_text() != "untouched":
        return seed, "想定外のファイルがあります"
    return seed, ""


def main():
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    first = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    base = pathlib.Path(tempfile.mkdtemp(prefix="hemostat-kill-")).resolve()
    began = time.time()
    try:
        with concurrent.futures.ThreadPoolExecutor(7) as ex:
            rows = list(ex.map(lambda s: one(s, base), range(first, first + count)))
    finally:
        shutil.rmtree(base, ignore_errors=True)
    bad = [x for x in rows if x[1]]
    print(json.dumps(dict(patterns=count, failed=len(bad), seconds=round(time.time() - began, 1), failures=bad), ensure_ascii=False))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
