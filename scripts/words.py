#!/usr/bin/env python3
"""画面に出る日本語の文言を、式の部分を {} にして取り出す。英訳の抜けを調べるために使う。"""
import glob, re, sys, pathlib

JA = re.compile(r"[ぁ-んァ-ヶ一-龥]")


def literals(line):
    """1 行の中の文字列を、入れ子の式も含めて順に返す。"""
    out, i, n = [], 0, len(line)

    def string(i):
        buf = ""
        while i < n and line[i] != '"':
            if line[i] == "\\":
                buf += {"n": "\n", '"': '"', "\\": "\\", "t": "\t"}.get(line[i + 1], line[i + 1]); i += 2
            elif line.startswith("$$", i):
                buf += "$"; i += 2
            elif line.startswith("${", i):
                i = code(i + 2, True); buf += "{}"
            else:
                buf += line[i]; i += 1
        out.append(buf)
        return i + 1

    def code(i, inner):
        depth = 0
        while i < n:
            c = line[i]
            if c == '"':
                i = string(i + 1); continue
            if c == "'" and i + 2 < n and (line[i + 2] == "'" or line[i + 1] == "\\"):
                i += 3 if line[i + 2] == "'" else 4; continue
            if line.startswith("//", i) and not inner:
                return n
            if c == "{": depth += 1
            if c == "}":
                if inner and depth == 0: return i + 1
                depth -= 1
            i += 1
        return i

    code(0, False)
    return out


def collect(paths):
    seen = {}
    for p in paths:
        for l in open(p):
            for s in literals(l):
                if JA.search(s) and s not in seen: seen[s] = p
    return seen


# 開発用の台本の知らせ、AI への依頼文、デモの収録文は訳さない。
SKIP = re.compile("依頼の形式が違います|台本を読めません|^{}: (不明な|開いている|押せる|メニュー|画面に|コードに|収まらない)|画像を保存できません|開いているファイルがありません$|出力形式を保って|メールアドレスは先頭|監視の仕組みは|ログ以外の出力先|^You are |Reply with exactly|^日本語で$|既存のテストが、合成|^連絡先を伏せて|利用者 ID と項目|監視の仕組みが|項目の順序と利用者|^ログの整形に|^文字列を作るだけ|^日次レポートの|^report も line|^2 人分の|^改行の数だけ|^line の中で|^伏せ終えた値|^Masked を|^1 行を作る処理|^4 桁以上|^（復元用$|^指摘が求める$|^伏せ$|^テストに書いた入力$|^このテストが失敗する$|^操作ログ$|^落ち$")


def main():
    """assets/words.tsv から core/words_data.blood を作り、訳のない文言があれば失敗する。"""
    root = pathlib.Path(__file__).resolve().parent.parent
    # 改行を含む文言は、表の中では \\n と書く。
    pairs = [[c.replace("\\n", "\n") for c in l.rstrip("\n").split("\t")] for l in open(root / "assets/words.tsv")]
    table = {}
    bad = []
    for ja, en in pairs:
        if ja in table: bad.append(f"重複: {ja}")
        if ja.count("{}") != en.count("{}"): bad.append(f"差し込みの数が違う: {ja}")
        if JA.search(en.replace("日本語", "")): bad.append(f"訳に日本語が残っている: {ja}")
        table[ja] = en
    files = [root / x for x in ("app/app.blood", "app/flow.blood", "app/multi.blood", "app/mention.blood", "app/reach.blood", "app/contract.blood", "app/diagnosis.blood", "app/arena.blood", "app/view.blood", "app/view_contract.blood", "app/view_diagnosis.blood", "app/view_arena.blood", "app/menu.blood", "app/main.blood", "cli/main.blood", "core/demo.blood", "core/scope.blood", "core/contract.blood", "core/diagnosis.blood", "core/policy.blood", "core/arena.blood", "core/lens.blood", "core/finding.blood", "core/verify.blood", "core/ai.blood", "core/local.blood", "core/session.blood", "core/store.blood", "core/strix.blood", "core/report.blood", "core/guard.blood", "core/map.blood", "core/sarif.blood", "app/pentest.blood", "app/view_pentest.blood", "cli/pentest.blood", "core/surface.blood", "core/cage.blood", "core/weakness.blood", "core/pentest.blood", "core/probe.blood", "core/brief.blood", "core/range.blood")]
    for s in collect(files):
        if s not in table and not SKIP.search(s): bad.append(f"訳がない: {s!r}")
    q = lambda s: s.replace("\\", "\\\\").replace('"', '\\"').replace("$", "$$").replace("\n", "\\n")
    exact = [(a, b) for a, b in table.items() if "{}" not in a]
    # 固定の文字が多い型から順に当てはめる。
    forms = sorted([(a, b) for a, b in table.items() if "{}" in a], key=lambda x: -len(x[0].replace("{}", "")))
    out = "/// scripts/words.py が assets/words.tsv から作る。直接は編集しない。\nnamespace hemo.words\n\n"
    for name, rows in (("EXACT", exact), ("FORMS", forms)):
        out += f"const {name}: [(str, str); {len(rows)}] = [\n" + "".join(f'    ("{q(a)}", "{q(b)}"),\n' for a, b in rows)[:-2] + "\n]\n"
    (root / "core/words_data.blood").write_text(out)
    print("\n".join(bad) if bad else f"ok: {len(table)} 件")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
