# Security Policy

English | [日本語](#セキュリティポリシー)

## Reporting a vulnerability

Please report vulnerabilities in Hemostat privately through [GitHub's vulnerability report form](https://github.com/karamage/hemostat/security/advisories/new).
Do not open a public issue or pull request for them.

Include what you can of the following:

- The commit you used, your macOS version, and whether it happened in the app or `hemotool`
- Steps to reproduce, ideally with a small Blood project or report file made from synthetic data
- What an attacker gains

Remove real keys, tokens, and personal data before you send anything. Redaction in exported records is pattern-based and can miss some.

Hemostat is maintained by an individual, so there is no guaranteed response time and no bug bounty.
Please keep the details private until a fix is available.

## Supported versions

Fixes are made only on the latest `main`. There are no maintained release branches.

## What counts as a vulnerability

Examples of what to report:

- Project code runs before you trust the folder
- A pentest attack or fix test escapes the isolation: it reaches the network, writes outside its allowed folders, or reads ordinary files in your home folder
- Opening a project or importing a SARIF or Strix report runs a command, opens a link, or reads or writes files outside the project
- An AI reply changes project files without you accepting and saving it
- Source code leaves the Mac while AI is turned off
- A key, token, or contact detail in a common format appears unredacted in an exported record or `hemotool` output

These are documented behavior or intentional, so they are not vulnerabilities:

- The weaknesses in `demo/`, `demo-ja/`, `demo-shop/`, and `quality/pentest/projects/`. They are there on purpose, and the keys and contact details in demos and tests are synthetic
- Source code being sent unredacted to the AI you configured
- Harm from code in a folder you chose to trust, unless it gets past the isolation described in the README
- A weakness in your own project that a pentest missed. A public issue is fine for this if it contains nothing sensitive

Report vulnerabilities in the Blood compiler or standard library to [Blood](https://github.com/anomalyco/blood), and those in Strix to [Strix](https://github.com/usestrix/strix).

For how Hemostat isolates tests and handles data, see [Isolation](README.md#isolation) and [Data handling and safety](README.md#data-handling-and-safety).

---

# セキュリティポリシー

[English](#security-policy) | 日本語

## 脆弱性の報告

Hemostat の脆弱性を見つけたら、[GitHub の報告フォーム](https://github.com/karamage/hemostat/security/advisories/new) から非公開で知らせてください。
公開の Issue や Pull Request には書かないでください。報告は日本語でも英語でもかまいません。

わかる範囲で、次の内容を書いてください。

- 使ったコミット、macOS のバージョン、アプリと `hemotool` のどちらで起きたか
- 再現の手順。合成データで作った小さな Blood プロジェクトや報告書のファイルがあると助かります
- 攻撃者にできること

送る前に、本物の鍵、トークン、個人情報を取り除いてください。書き出した記録の伏せ字は書式からの推定なので、漏れることがあります。

個人で開発しているため、返信の期限は約束できません。報奨金もありません。
修正が公開されるまで、詳細は公開しないでください。

## 対応するバージョン

修正するのは最新の `main` だけです。過去の版を保守するブランチはありません。

## 脆弱性として扱うもの

たとえば、次のような問題を報告してください。

- フォルダを信頼する前に、プロジェクトのコードが動く
- ペンテストの攻撃や修正のテストが隔離を抜ける。通信する、許可された場所の外に書き込む、ホームフォルダの通常のファイルを読む、など
- プロジェクトを開くか、SARIF や Strix の報告書を取り込むだけで、コマンドが動く、リンクが開く、プロジェクトの外のファイルが読み書きされる
- 採用と保存をしていないのに、AI の返答でプロジェクトのファイルが変わる
- AI を無効にしているのに、コードが Mac の外へ送られる
- 一般的な書式の鍵、トークン、連絡先が、書き出した記録や `hemotool` の出力に伏せられずに残る

次のものは、説明済みの動作か意図したものなので、脆弱性には含めません。

- `demo/`、`demo-ja/`、`demo-shop/`、`quality/pentest/projects/` にある弱点。わざと入れたもので、デモやテストの鍵と連絡先は合成データです
- 自分で設定した AI に、コードが伏せられずに渡ること
- 自分で信頼したフォルダのコードによる被害。ただし、README に書いた隔離を抜けるものは報告してください
- 自分のプロジェクトの弱点を、ペンテストが見逃したこと。機密を含まなければ、公開の Issue で知らせてください

Blood のコンパイラや標準ライブラリの脆弱性は [Blood](https://github.com/anomalyco/blood) へ、Strix の脆弱性は [Strix](https://github.com/usestrix/strix) へ報告してください。

テストの隔離とデータの扱いは、README の [隔離](README.ja.md#隔離) と [データの扱いと安全](README.ja.md#データの扱いと安全) にあります。
