# Hemostat

English | [日本語](README.ja.md)

![Platform: macOS 15+ (Apple Silicon)](https://img.shields.io/badge/platform-macOS%2015%2B%20%28Apple%20Silicon%29-111111)
![Language: Blood v0.0.27](https://img.shields.io/badge/Blood-v0.0.27-9b1c1c)
![Reports: SARIF 2.1.0 & Strix v1.8.1](https://img.shields.io/badge/reports-SARIF%202.1.0%20%7C%20Strix%20v1.8.1-2563eb)
![CLI: hemotool](https://img.shields.io/badge/CLI-hemotool-374151)
![UI: English & Japanese](https://img.shields.io/badge/UI-English%20%7C%20%E6%97%A5%E6%9C%AC%E8%AA%9E-4b5563)

**An AI penetration testing IDE and headless CLI for the [Blood](https://github.com/anomalyco/blood) programming language, native on macOS.**

Open a project and press **Start pentest**. An AI model reads your code from an attacker's point of view, writes an attack for each weakness it suspects, and runs that attack in an isolated copy on your Mac.
Only attacks that succeed are reported as **Proven**. Hemostat then asks for a fix and checks, in the copy, that the attack no longer works and no other test broke.

You review the attack test and the fix hunk by hunk, run the same tests before and after, and confirm. Nothing in your project changes until you accept and save it.

![Hemostat pentest result: five attacks succeeded against the bundled shop demo, each with a verified fix, next to a map of the attack surface](docs/images/pentest.png)

| Capability | What Hemostat provides |
|---|---|
| AI penetration testing | Map the attack surface, hunt for unknown weaknesses, prove each with a failing attack test in an OS sandbox, and verify a fix (`⌥⌘P`) |
| Built-in security diagnosis | Check one-sentence function rules and namespace `needs` capability policies without an external scanner |
| SARIF & Strix import | Load SARIF 2.1.0 `.sarif` files and Strix v1.8.1 folders read-only and jump straight to the reported Blood line |
| Human-in-the-loop AI fixes | Generate regression tests and compare 3 fix strategies in AI Patch Arena (`⌘K`, `⌥⌘A`); nothing changes until you accept each hunk |
| Before/after test proof | Verify in a scratch copy that a previously failing test now passes unchanged, then export redacted Markdown and JSON evidence |
| Headless CI CLI (`hemotool`) | Run the same pentest in CI with JSON or SARIF output, and enforce `.hemostat/` security contracts and permission policies in terminal and CI without opening the app |
| Local-first defaults | AI is disabled by default (`Nothing leaves this Mac`); supports Claude Code or a local OpenAI-compatible server on `127.0.0.1` |

## Contents

- [When to use Hemostat](#when-to-use-hemostat)
- [Getting started](#getting-started)
- [Run a pentest](#run-a-pentest)
- [Fix an imported report (demo)](#fix-an-imported-report-demo)
- [Diagnose without an outside report](#diagnose-without-an-outside-report)
- [Language switching (English / Japanese)](#language-switching-english--japanese)
- [Around the window](#around-the-window)
- [Use on your own project](#use-on-your-own-project)
- [Using AI](#using-ai)
- [Feature reference](#feature-reference)
- [Headless CLI (`hemotool`)](#headless-cli-hemotool)
- [Data handling and safety](#data-handling-and-safety)
- [Troubleshooting](#troubleshooting)
- [FAQ](#faq)
- [Development](#development)
- [License](#license)

## When to use Hemostat

Use it before you ship, to answer "what could someone do to this code?" with evidence instead of a list of guesses:

1. Start a pentest and watch weaknesses move from hypothesis to proven, or get rejected.
2. Open a proven weakness to read how it is reached, the attack test, and what actually happened.
3. Accept the attack test as a regression test, then review the verified fix.
4. Run the same tests before and after to confirm the result changed.
5. Export the report, or the record for a single weakness.

If you already have a scanner report, import it and start from step 4 of the same workflow.

After the fix, you can save the rule you want to keep—such as "Keep only the last 4 digits of phone numbers"—in your project.
If related code changes later, Hemostat flags the rule for recheck.

### Supported code

**Hemostat only works on code written in the [Blood](https://github.com/anomalyco/blood) programming language.**
It cannot be used on TypeScript, Python, or other language projects.
Hemostat itself is written in Blood v0.0.27.

### What Hemostat does not do

Hemostat is a tool for fixing your own code or code you have permission to modify. It does not:

- Attack live systems. Attacks are Blood tests that call functions in a copy of your source code. Hemostat never connects to a host, URL, or running service. To test a deployed system, use a separate tool such as [Strix](https://github.com/usestrix/strix) and import its results.
- Prove that code is safe. "Nothing found" means no attack succeeded in the code that was examined. Dependencies, configuration, and infrastructure are out of scope.
- Execute commands or open links embedded in imported reports.

### Terminology

| Term | Meaning |
|---|---|
| Hypothesis | A weakness the AI suspects. It is not a finding until its attack succeeds |
| Proven | A weakness whose attack test failed on the current code, and that a separate review did not refute |
| Attack test | A Blood test that asserts the safe behavior; it fails while the weakness exists |
| Finding | One issue from an imported scan report, or one violation detected by built-in diagnosis |
| Regression test | A test that checks whether a fixed problem comes back |
| Proposal | A candidate code change; your code does not change until you accept hunks |
| Verification | Running the Blood type checker and test suite |
| Rule / Requirement | A one-sentence specification you want to keep upholding after the fix |
| Access (`needs`) | Capabilities such as files or network declared in Blood code for a function |
| Copy (scratch copy) | A temporary copy of the project folder used to run verification safely |

## Getting started

### Requirements

- Apple Silicon Mac with macOS 15 or later
- Xcode Command Line Tools 16.3 or later (install with `xcode-select --install` if missing)
- Internet access for initial toolchain setup

The macOS and Command Line Tools versions are required by Blood v0.0.27.

### Download the app

1. Download [**Hemostat.dmg**](https://github.com/karamage/hemostat/releases/latest/download/Hemostat.dmg), open it, and drag Hemostat to Applications. It is signed with a Developer ID and notarized by Apple.
2. Install Blood v0.0.27, which Hemostat uses to run attacks and tests:

```sh
curl -fsSL https://blood-lang.org/install.sh | sh -s -- --version 0.0.27 --no-default
```

`--no-default` adds v0.0.27 under `~/.blood/toolchains/` and leaves any Blood version you already use as the default.

If Hemostat was open while you installed Blood, reopen it.

### Build from source

Run from this repository folder:

```sh
scripts/setup.sh      # Installs Blood v0.0.27 into .toolchain/ (~250 MB; does not modify PATH)
scripts/package.sh    # Builds dist/Hemostat.app
open dist/Hemostat.app
```

After the first time, you only need `open dist/Hemostat.app`.

You do not need an AI provider, account, or Strix installed to try the bundled demo.

## Run a pentest

### Try it on the bundled shop

On first launch, Hemostat opens in English on the **Pentest** screen with a small shop project.
Click **Start pentest**. It takes well under a minute.

> [!NOTE]
> In this demo the AI replies are recorded, so nothing is sent anywhere. The attacks and the fix checks really run on your Mac.

Select a weakness on the left to open its record:

![Hemostat weakness record for a path traversal: severity, claim, cited source lines, and the attack test that succeeded](docs/images/pentest-proof.png)

Click **Fix this weakness** and follow the blue button. You accept the attack test, run it before the fix, review the verified fix, and run it again:

![Hemostat after fixing a path traversal: the attack test failed before the fix and passes after it](docs/images/pentest-fixed.png)

### Run it on your own project

1. Click **Open a folder** and choose a folder containing `package.blood` or `workspace.blood`. The attack surface appears at once; no code runs and nothing is sent.
2. Choose an AI in **Settings** (see [Using AI](#using-ai)). The screen shows where your code will be sent and the maximum number of requests.
3. Choose a depth and click **Start pentest**. Hemostat asks once whether you trust the folder.

| Depth | What it does |
|---|---|
| Quick | One pass over every function |
| Standard | Three passes: input flow and leaks, auth and business rules, boundaries and hostile input |
| Deep | Standard, plus a second look for what the first passes missed |

You can stop at any time and resume. After you edit code, **Re-test changed functions** examines only functions whose code, or the code they call, changed.

### How a weakness becomes "Proven"

| Step | What happens | What drops it |
|---|---|---|
| Hunt | The model names a function, the lines that cause the weakness, and what an attacker gains | A cited line that is not in your code |
| Attack | The model writes an attack test and a control test for valid use. Both run in the copy | The attack fails, the control fails, or the test breaks for another reason |
| Refute | A separate request, told to be skeptical, checks whether the behavior is intended or unreachable | If the reviewer disagrees, or it depends on facts outside the code, the weakness goes to **Needs your judgment** and is not counted as proven |
| Fix | The model writes a fix, and all tests run again in the copy | The attack still works, or another test breaks. The weakness stays, marked **Fix not verified** |

A fix that asks for new permissions (`needs`) is not run until you allow it.

### Isolation

Attack and fix tests run under macOS `sandbox-exec`: no network, no writes outside the copy and Hemostat's own work folders, no reading of ordinary files in your home folder, and no programs other than the Blood toolchain and the system compiler. Tests start with an empty environment, so your shell's keys and tokens are not passed in.
If `sandbox-exec` is unavailable, only tests that cannot touch the OS are run, and the report says so. If Hemostat itself was started inside another sandbox, macOS does not allow a second one, so the pentest stops without running anything.

## Fix an imported report (demo)

From the menu bar, choose **File → Open the demo that fixes an imported report**. It contains one finding from an outside scanner.
Buttons along the top bar follow the workflow from left to right. **The next recommended action is highlighted with a blue outline**, and unavailable actions are dimmed.
The blue button at the bottom right performs the same next step.

### 1. Check before the fix

Click **Check before the fix**.
Of the 3 tests, `masks contacts in log output` fails.
In the bottom panel, you can compare the expected and actual values.

![Hemostat before-fix verification view: 1 of 3 Blood tests fails, highlighting unmasked email and phone values](docs/images/before.png)

### 2. Skip rules for now

Click **Continue without rules** at the bottom right.
You can try rules once you are familiar with the flow (see [Keep rules over time (AI Security Contract)](#keep-rules-over-time-ai-security-contract)).

### 3. Propose a fix

Click **Propose** to open the instruction prompt.
The demo pre-fills the instruction, so click **Propose** inside the dialog.

### 4. Accept or reject each change

Three hunks appear. Red lines are removed; green lines are added.

![Hemostat hunk-by-hunk proposal diff view with Accept and Reject buttons for each change](docs/images/proposal.png)

| Hunk | Change | Choice |
|---|---|---|
| 1st | Call the masking helpers in the log formatting line | **Accept** |
| 2nd | Reword a comment unrelated to the fix | **Reject** |
| 3rd | Helper functions that mask email and phone values | **Accept** |

This lets you practice keeping only the changes you actually want when a proposal includes unnecessary edits.

### 5. Verify the fix

Click **Verify the fix**.
All 3 tests pass, and Hemostat shows **Evidence: tests that failed before the fix and pass after it: 1**.

### 6. Confirm and save

1. Compare the before and after results, then click **Mark as confirmed**.
2. Click **Save all** (or **Save**). This is the first time Hemostat writes to your project files.
3. Click **Export the record**. Markdown and JSON reports are written to `hemostat-reports/` in the project.

The exported record contains the original finding, the accepted diff, before/after test results, and what was not verified.

### Try again from scratch

From the menu bar, choose **File → Recreate the demo from scratch**.
The previous demo folder is renamed and kept rather than deleted.

> [!NOTE]
> This demo's proposed fixes, suggested rules, and test proposals are pre-recorded. No AI is called.
> Type checking and tests run for real.

## Diagnose without an outside report

You need neither a scanner report nor AI.
From the menu bar, choose **File → Open the demo without an outside report** to try this flow:

1. Open **Check** (`⇧⌘D`) on the left. It shows the inspected scope, unreadable files, and declared access. Initially it says **No rules yet**.
2. Click **Choose a function**, pick `contacts.log.line`, click **Write a rule**, and enter `Mask email and phone`.
3. The right panel lists tests that call this function along with the lines they compare. Read the assertion and click **Link** on `masks contacts in log output`.
4. Click **Check with tests**. Hemostat reports **Violations: 1** and displays expected vs. actual values side by side, redacting contact values in the actual output.
5. Fix the issue using **Compare fixes** or **Propose**, then click **Check with tests** again.

![Hemostat built-in security diagnosis view showing one rule violation for masking contacts, with expected and actual test output on the right](docs/images/diagnosis.png)

Violations are also added to **Findings**, where you can resolve them with the same workflow as imported reports.

Every rule receives one of the following states. Unchecked rules are never counted as passing:

| State | Meaning |
|---|---|
| Violated | A linked test failed, access increased, or a forbidden permission is declared |
| Cannot check | The target function is missing or the file cannot be read |
| Recheck | Related code or tests changed after the last check |
| Open | No test is linked to verify this rule |
| Not run | Tests exist, but have not been run yet or were stopped early |
| Claimed passing | Recorded as passing, but not verified on this Mac |
| Upheld | Verified on the current version of the code |

**Proof** is shown after a fix only when a test that failed during the violation now passes without having been modified.
If the test itself was altered to make it pass, Hemostat shows **No proof**.

### Ask AI to suggest rules

When AI is configured, you can click **Suggest rules** after selecting a function.
Before sending anything, Hemostat displays the exact files and destination. Opening Check alone never sends code.

Suggestions include cited source lines, what existing tests compare, and open uncertainties.
Any suggestion referencing non-existent lines or tests is discarded before display, and nothing enters your rules or diagnosis until you accept it.

### Define namespace permission policies

Rules like "this namespace must not use network access" can be defined per namespace rather than per function.
Under **Declared access** in **Check**, click **Add a rule** to write to `.hemostat/policy.json`:

```json
{
  "format": 1,
  "rules": [
    { "id": "contacts-log-no-net", "namespace": "contacts.log", "denyNeeds": ["std.sys.Net"] }
  ]
}
```

Any function later added to that namespace that declares a forbidden capability in `needs` is flagged as a violation immediately without running tests.
Namespace matching is exact: a rule for `contacts.log` does not apply to `contacts` or `contacts.log.sub`.
Policy checks inspect declarations only and do not verify runtime behavior.

### Combine with outside reports

If a Strix run includes coverage data, it appears under **Outside reports** in **Check** as stated by the reporter.
Stopped or incomplete scans are clearly labeled. Neither is added to local pass counts.

Click **Export the diagnosis** to write results, code versions, state transitions, and open gaps to `hemostat-reports/`.

## Language switching (English / Japanese)

Hemostat defaults to **English** across the UI, bundled demo, `hemotool` CLI, and exported records, and can switch between English and Japanese at any time:

- **UI**: Click **日本語** / **English** in the bottom-right status bar, or use **View → Show in Japanese (日本語)**, **Settings (`⌘,`)**, or **Find a command (`⇧⌘P`)**.
- **Demo data**: Switching language while the bundled demo is open automatically switches between the English demo (`demo/`) and the Japanese demo (`demo-ja/`). Each demo keeps its own saved state, so switching back preserves your work.
- **CLI (`hemotool`)**: Defaults to English. Pass `--lang ja` (or set `HEMOSTAT_LANG=ja`) for Japanese output, and `--lang en` for English.
- **README**: Switch between [English](README.md) and [日本語](README.ja.md) using the link at the top of either file.

## Around the window

| Area | Contents |
|---|---|
| Top | Open folder, import results, save, and workflow buttons in order |
| Left | Pentest, Check, Findings, Rules, Files, Search, and Access panels |
| Center | The Pentest screen (always the first tab) and the code editor, including inline proposal diffs |
| Right | Selected finding/evidence, Rules, Proposal, Ask AI, and next step at the bottom |
| Bottom | Verify results, Compare fixes (Arena), Compiler diagnostics, Work log |

The bottom-right status bar always shows the language toggle (`日本語` / `English`) and whether code can leave your Mac (for example, `Nothing leaves this Mac`).

When you know the name of an action, press `⇧⌘P` (**Find a command**).
All actions are also in the menu bar with their keyboard shortcuts on the right.

Findings have four statuses:

| Status | Meaning |
|---|---|
| Open | Not started yet |
| In progress | Verification or editing has started |
| Confirmed | You compared before/after results and confirmed the fix |
| Recheck | Code changed after confirmation |

## Use on your own project

1. Click **Open a folder** in the top bar and choose a folder containing `package.blood` or `workspace.blood`.
2. Click **Import results** and pick a scan result. Original report files are never modified.
3. Select a finding on the left and follow the same workflow as the demo.
4. Before the first verification run, Hemostat asks whether you trust the folder. **Verification runs test code on your Mac**, so only trust folders whose authors you trust. No project code runs until you trust it.

Supported report formats:

| Format | What to choose |
|---|---|
| Strix v1.8.1 | Folder containing `run.json` and `vulnerabilities.json` |
| SARIF 2.1.0 | A `.sarif` file |

If a finding has no line number, it appears as **Location unknown**.
Select lines in the editor and click **Link to selected lines** on the right to attach a location manually.

Even without AI configured, you can edit code by hand and use before/after verification, rules, and record export.

## Using AI

AI is disabled by default. Open **Settings** (`⌘,`) to choose one of the following modes.

### External command

Runs a command that reads the prompt from stdin and writes the response to stdout.
If you have Claude Code installed, for example:

```sh
claude -p --model haiku
```

Nothing is sent until you check **Allow passing the selected code and finding to this command**.
Where code is sent depends on the command you configure.

When the command is `claude`, Hemostat adds flags to keep usage minimal if they are not already set: the model defaults to `haiku`, and tools, MCP, and settings loading are disabled.

### Local model on this Mac

Choose **Model on this Mac** and enter the port number and model name separated by a space (for example: `1234 qwen3-coder`).
Hemostat connects only to an OpenAI-compatible server on `127.0.0.1`.
The transport layer has unit tests, though it has not yet been tested against a live local server.

### How AI replies are handled

Every AI reply is shown as a proposal and is never applied automatically.
Hemostat rejects replies before displaying them if they:

- Modify existing tests
- Edit files that were not sent to the model
- Target a code version that has changed since the request was sent

## Feature reference

### Fix a finding automatically

When AI is configured, **Fix this finding automatically** (`⌥⌘↩`) appears in the right panel.
It orchestrates regression test generation, fix proposals, and verification, stopping whenever human judgment is needed:

1. Runs existing tests before the fix.
2. If no test captures the finding, asks AI for a regression test, verifies it fails on the unfixed code, and retries with feedback if it does not.
3. **You** read the proposed test and accept or reject it.
4. Asks AI for a fix; if type checking or tests fail in a scratch copy, asks AI to repair it with the error details.
5. **You** accept or reject each hunk.
6. Re-runs the same tests and reports whether a previously failing test now passes.
7. **You** compare before/after results and confirm.

AI never accepts changes, confirms findings, or saves files on your behalf.
Any fix that introduces new capabilities (network, process execution, file I/O, etc.) is held until you read it and explicitly allow testing it in a scratch copy.
Regression tests that touch the real OS environment are rejected.

### Keep rules over time (AI Security Contract)

Each rule consists of a target function, a one-sentence specification, and how it is verified.
Open **Rules** (`⌘8`) on the left to see all project rules ordered by those needing attention first.

![Hemostat AI Security Contract view showing 4 project security rules marked as Upheld, Violated, and Open](docs/images/contract.png)

| State | Meaning |
|---|---|
| Upheld | Linked tests pass on the current code version |
| Violated | A linked test fails or required access increased |
| Recheck | Target function, callees, or linked tests changed since last verification |
| Target missing | Function was renamed, moved, or deleted |
| Open | No linked test yet |
| Not run | Linked tests exist, not yet run |
| Claimed passing | Passing record exists in the project, not verified on this Mac |

- **Suggest rules** (`⌘R`): Proposes 2–5 rules from the finding, types, and existing tests. Nothing is saved until adopted.
- **Write a rule** (`⌥⌘R`): Attaches a rule to the function under the cursor without AI.
- **Create a test**: Proposes a synthetic-data test for an open rule and links it on acceptance.
- **Check all rules** (`⇧⌘R`): Runs type checking and tests in a scratch copy.

Simply having a test that calls a function does not mark a rule as verified; only tests you explicitly **Link** count.
Comment, whitespace, or unrelated function edits do not trigger Recheck.

Adopted rules are stored one per JSON file under `.hemostat/contract/` so you can commit them to Git and share them across your team and CI.
Adopted rules are also included when asking AI for fixes.

### Compare fixes (AI Patch Arena)

**Compare fixes** (`⌥⌘A`) generates three candidate fixes using different strategies and verifies each in its own scratch copy:

| Candidate | Approach |
|---|---|
| Smallest fix | Change as few lines as possible |
| Type constraint | Use types so misuse is caught by the type checker |
| Separate concerns | Isolate security-sensitive logic into a dedicated function |

Hemostat compares line diff counts, type check, test results, upheld rules, added access, and added error types side by side.

![Hemostat AI Patch Arena comparing 3 fix strategies side by side, with 2 of 3 passing Blood tests and security rules](docs/images/arena.png)

- Candidates that request new capabilities are not executed until you click **Read it, run it**.
- Choosing a candidate opens it as a normal proposal where you still accept or reject individual hunks and re-verify.
- If the code changes after comparison, Hemostat marks the table as stale.

### Inline status above functions (Security Lens)

Above functions related to a finding, Hemostat displays a single inline line showing `needs`, related tests, findings, and rule states.
Clicking items jumps to declarations, tests, findings, or rules. Nothing is written into source files.
Press `⇧⌘I` to cycle between **Related functions**, **All functions**, and **Off**.

### Callers and declared access

- Selecting a finding queries the Blood compiler for callers of the enclosing function and tests that reach it, shown under **Finding**.
- **Access** (`⌘7`) on the left groups functions declaring `needs` by capability (network, filesystem, etc.).

### Revert only accepted changes

In the right **Proposal** tab, **Revert only the accepted changes** (`⌥⌘Z`) undoes accepted hunks while preserving manual edits.

### Reading and editing code

Hover over a symbol to see its type, `needs`, `fails` (declared errors), and doc comments.
In the Ask panel, type `@` followed by a file name to attach files. Every file to be sent is listed before you submit.

### Key shortcuts

Press `⇧⌘/` to view the full list.

| Action | Shortcut |
|---|---|
| Find a command / Open a file / Go to symbol | `⇧⌘P` / `⌘P` / `⇧⌘O` |
| Propose a fix / Ask about selection | `⌘K` / `⌘L` |
| Accept this change / Reject this change | `⌘Y` / `⌘N` |
| Next undecided change / Accept all remaining | `⌥⌘↓` / `⇧⌘Y` |
| Verify / Stop run | `⌘↩` / `⌘.` |
| Open Pentest / Start or resume | `⌥⌘0` / `⌥⌘P` |
| Return to the code editor | `⌘0` |
| Open Check / Check all rules | `⇧⌘D` / `⇧⌘R` |
| Mark as confirmed / Export record | `⇧⌘↩` / `⌘E` |
| Save / Save all | `⌘S` / `⌥⌘S` |
| Find in file / Replace / Search workspace | `⌘F` / `⌥⌘F` / `⇧⌘F` |
| Go to definition / Back | `⌘B` / `⌃-` |
| Select next occurrence / Select all occurrences | `⌘D` / `⇧⌘L` |
| Move line / Duplicate line | `⌥↑↓` / `⌥⇧↑↓` |
| Jump to matching bracket | `⇧⌘\` |

Option-click adds multiple carets.

## Headless CLI (`hemotool`)

`hemotool` runs the same importing, contract checks, diagnosis, and verification from the terminal or CI.

```sh
scripts/blood.sh build cli --release -o .build/hemotool
export HEMOSTAT_BLOOD="$PWD/.toolchain/blood-0.0.27/blood"
```

| Command | Description |
|---|---|
| `.build/hemotool pentest <folder> --map [--json]` | Draw the attack surface. No AI, and no code runs |
| `.build/hemotool pentest <folder> --trust --ai "claude" [options]` | Hunt, prove, and verify fixes. Sends source code to the command given with `--ai` |
| `.build/hemotool findings <folder> [--json] [--lang en\|ja]` | List findings and whether each location matches current code |
| `.build/hemotool verify <folder> --trust [--json] [--lang en\|ja]` | Run type checking and tests in a scratch copy |
| `.build/hemotool contract <folder> --trust [--strict] [--json] [--lang en\|ja]` | Check whether adopted rules hold |
| `.build/hemotool diagnose <folder> [--verify --trust] [--strict] [--json] [--lang en\|ja]` | Check rules and permission policies; read-only unless `--verify --trust` is passed |

`--trust` confirms that you trust running test code from `<folder>` on this machine.
Output defaults to English; pass `--lang ja` (or set `HEMOSTAT_LANG=ja`) for Japanese.

The bundled `demo/` project contains the unfixed code, so verification fails before fixing:

```console
$ .build/hemotool verify demo --trust
Type check	passed
Tests	failed	2/3
passed	adds a newline per entry
passed	keeps field order and user id
failed	masks contacts in log output
```

(The Japanese demo is in `demo-ja/`, e.g., `.build/hemotool verify demo-ja --trust --lang ja`.)

| Exit code | Meaning |
|---|---|
| `0` | Passed / clear |
| `1` | Failed, violated, or incomplete |
| `2` | Usage or input error |

`pentest` exits `1` when a weakness is proven at or above `--fail-on` (default: any severity), and `2` when it could not finish or left functions unexamined. An incomplete run is never reported as clean.

| `pentest` option | Meaning |
|---|---|
| `--depth quick\|standard\|deep` | How many passes to make |
| `--no-fix` | Stop after proving; do not write fixes |
| `--fresh` | Ignore earlier results. By default, unchanged functions are not examined again |
| `--jobs N` / `--limit N` | Requests in parallel / maximum number of requests |
| `--fail-on critical\|high\|medium\|low` | Severity that makes the exit code `1` |
| `--json` / `--sarif` / `--md` | Output format |
| `--save` | Also write Markdown, JSON, and SARIF to `hemostat-reports/` |

`contract` exits `1` if any rule is violated or needs recheck. Open rules are reported as a count unless `--strict` is set, in which case they also exit `1`.

`diagnose` exits `1` on violations, stopped runs, or unreadable files, and `2` on invalid policy configuration or `--verify` without `--trust`. With `--strict`, unregistered, open, unrun, and stale rules also exit `1`. It always inspects files saved on disk.

### Running in CI

Commit `.hemostat/` to Git so CI enforces the same rules and policies:

```sh
hemotool pentest . --trust --ai "claude" --fail-on high --sarif > pentest.sarif   # Block on proven high-severity weaknesses
hemotool diagnose . --json > diagnosis.json              # Check permission policies without running code
hemotool diagnose . --verify --trust --strict            # Verify rules with tests and fail on open rules
```

`pentest` sends source code to the AI command and needs its credentials. `--verify` executes tests from the change on the CI runner. In repositories accepting external pull requests, run it in a job without secrets.

## Data handling and safety

### Where Hemostat writes

| Location | Contents | When written |
|---|---|---|
| Project source files | Accepted changes and manual edits | When you press **Save** |
| Project `.hemostat/contract/` | Adopted rules | When you adopt or update rules |
| Project `.hemostat/policy.json` | Namespace permission policies | When you add a policy rule |
| Project `hemostat-reports/` | Exported Markdown and JSON records | When you click **Export** |
| `~/Library/Application Support/Hemostat` | Workspace state, bundled demos, recovery snapshots | During use |

Verification runs in a temporary scratch copy, leaving no build artifacts in your project folder.
You can override the state directory with `HEMOSTAT_HOME`.

### Secrets and redaction

- Workspace state includes unsaved edits and recovery originals. It is stored with owner-only permissions, but is **not redacted**. You can clear recovery snapshots via **Delete recovery data** in **Settings**.
- Exported records, findings sent to models, and `hemotool` output redact API keys, tokens, and contact details.
- When AI is enabled, **the source code you edit is sent unredacted**. A pentest sends every function it examines, together with the functions it calls.
- Redaction is pattern- and name-based. Always review exported records before sharing them.

### Interpreting results

- **Evidence** only means that a test which failed before the fix now passes after the fix. A human must review whether the test genuinely covers the issue.
- Passing tests do not prove the same issue cannot occur on another code path.
- Pentest tests, and regression tests that touch the OS through test doubles such as `MemFs`, run in an OS sandbox. Ordinary verification runs in the Blood VM, which refuses OS access. Treat both as safeguards, not as permission to open untrusted code.

## Troubleshooting

| Symptom | Fix |
|---|---|
| "Blood v0.0.27 was not found" | Install it as in [Getting started](#getting-started) and reopen Hemostat. Also check [How Blood is located](#how-blood-is-located) |
| "No package.blood found..." | Open a folder containing `package.blood` or `workspace.blood` |
| "Recorded proposals only work on the initial demo..." | Choose **File → Recreate the demo from scratch** |
| "No results found" | For Strix, select the folder containing `run.json` and `vulnerabilities.json` |
| **Fix this finding automatically** is missing | Configure AI in **Settings** (and check consent for external commands) |
| External command fails with unclear error | The UI shows only the first line of stderr; run the same command in a terminal to inspect full output |
| A confirmed finding switched back to **Recheck** | Code changed after confirmation; click **Verify again** |

### How Blood is located

The Blood compiler is not bundled inside the app.
Verification, go-to-definition, and hover types require Blood v0.0.27, searched in this order:

1. Executable specified in `HEMOSTAT_BLOOD`
2. `.toolchain/blood-0.0.27/blood` walking up from the app location (installed by `scripts/setup.sh`)
3. `~/.blood/toolchains/v0.0.27/blood` (official Blood toolchain location)
4. `PATH`

If you move `dist/Hemostat.app` outside this repository, install v0.0.27 at location 3.
Even without Blood installed, you can still read code and findings.

`hemotool` checks `HEMOSTAT_BLOOD` first and falls back to `blood` on `PATH`.

### Distributing to other Macs

Use the DMG from [Releases](https://github.com/karamage/hemostat/releases).
The `dist/Hemostat.app` that `scripts/package.sh` builds is ad-hoc signed for local use and is not notarized by Apple.

With a Developer ID certificate and a saved notarytool profile, `NOTARY_PROFILE=name scripts/release.sh` builds a signed and notarized `dist/Hemostat-VERSION.dmg`.

## FAQ

### Can I use Hemostat with TypeScript, Python, Rust, or Go?

No. Hemostat works exclusively on projects written in the [Blood](https://github.com/anomalyco/blood) programming language (currently targeting Blood v0.0.27), because its type checks, test runner, caller lookup, and `needs` / `fails` capability inspection rely directly on the Blood compiler and LSP.

### Does Hemostat send my source code to an AI provider by default?

No. AI integration is off by default, and the bottom-right status bar confirms `Nothing leaves this Mac`. You can try the bundled demo, run built-in diagnosis, import SARIF/Strix reports, edit code manually, verify fixes, and run `hemotool` in CI with zero network calls. When you opt into AI, you can use an external CLI command (such as Claude Code) or a local OpenAI-compatible server on `127.0.0.1`.

### Does Hemostat automatically edit files or modify tests to pass?

Never. Every AI response is presented as a hunk-by-hunk diff proposal and is never written to disk until you accept hunks and press **Save**. Hemostat automatically discards AI replies that modify existing tests, touch files that were not sent, or target an outdated code version.

### How does Hemostat work with Strix and SARIF scanners?

Hemostat imports Strix v1.8.1 result folders (`run.json` and `vulnerabilities.json`) and standard SARIF 2.1.0 (`.sarif`) files read-only. It maps each finding to its Blood source line, lets you link unlocated findings manually, verifies fixes before and after, and exports redacted Markdown and JSON remediation records without modifying the original scan output.

### Can I enforce Hemostat security rules in CI?

Yes. Commit `.hemostat/contract/` and `.hemostat/policy.json` to Git and run `hemotool diagnose . --json` (read-only permission policy check) or `hemotool diagnose . --verify --trust --strict` (full test verification) in CI. See [Running in CI](#running-in-ci) for security notes on untrusted pull requests.

## Development

| Path | Role |
|---|---|
| `core/` | Importing, diagnosis, editing, proposals, contracts, arena, verification, recovery, reporting (UI-independent) |
| `app/` | UI and app state (`app/mac/` integrates the macOS menu bar) |
| `cli/` | `hemotool` CLI |
| `demo-shop/` | Bundled pentest demo and recorded AI replies (re-record with `hemotool pentest --record`) |
| `demo/` | English demo for fixing an imported report, with recorded proposals |
| `demo-ja/` | Japanese bundled demo and recorded proposals (run `python3 scripts/embed-demo.py` after editing `demo/` or `demo-ja/`) |
| `assets/words.tsv` | Japanese/English UI & CLI dictionary (run `python3 scripts/words.py` after editing) |
| `docs/images/` | English screenshots (`docs/images/ja/` holds Japanese screenshots) |
| `plans/` | Design and implementation plans |
| `quality/` | Acceptance test harnesses and recorded results |

```sh
scripts/blood.sh check        # Type check
scripts/blood.sh test core    # core tests
scripts/blood.sh test app     # app tests
quality/tools/round.sh 1      # Full acceptance suite (~4 min)
```

Measurement results, unevaluated areas, and known limitations are documented in [quality/README.md](quality/README.md).

## License

Hemostat is released under the [MIT License](LICENSE).
Third-party software notices are in [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
