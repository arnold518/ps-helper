# Changelog

Meaningful completed changes, newest first. Each entry says what changed and
why, the checks run, and their limits. Current state is in the
[status](STATUS.md).

## 2026-12-30

### psh config and psh help

- `psh config` shows and changes the settings, and shows the template and account in use. `psh`
  alone and `psh help` show what it can do, grouped by when it is needed.
- The user stopped work on `psh` here, so its two records are closed. `psh stress` waits.
- Checks: 152 tests pass on native Ubuntu. Not run on WSL.

### Time and memory limits in the settings

- `time` and `memory` in `config.toml` set the default limits of `psh run`. `-t` and `-m` still
  come first. A problem's own limits are no longer fetched, kept or used: they say little
  about another machine, and the user wants them only as a local safeguard.
- Checks: 141 tests pass on native Ubuntu. Not run on WSL.

### psh fetch, and psh run by problem type

- Added `psh fetch`: samples, graders and the problem's type from ps-checklist, without
  changing any file that has content. `psh new LINK` runs it. The title, link, type and limits
  go in the problem's `psh.toml`.
- `psh run` follows `type`, `special_judge`, `tolerance`, `time` and `memory` in `psh.toml`,
  adds `stub.cpp` and old C libraries, names what it compiles when there are several files,
  and says when the template is untouched.
- Graders and samples get fixed names, and `solution` in `psh.toml` names the files to write.
- `psh link` to another contest or problem removes what `psh.toml` said about the old one.
- Checks: 141 tests pass on native Ubuntu. Eleven real contests worked with a local copy of
  ps-checklist and its crawler, and one with the online release. Not run on WSL.

### psh run: decimals compared by value

- An answer with a decimal point or exponent now accepts an absolute or relative error of
  1e-6 without `-e`, which sets another limit. The user expected this from the checker.
- **Fixed:** `-e` accepted different large whole numbers, such as 10000000 and 10000001.
  Whole numbers must now be equal, even with `-e`.
- Checks: 111 tests pass on native Ubuntu, and A to G of a real contest still match their
  official samples. Not run on WSL.

## 2026-12-29

### psh run: graders, crash checks and clearer output

- Built the changes agreed in the [psh record](records/2026-12-28-psh-plan.md): no `-Wall`,
  1 GB of memory with the stack up to it, `grader.cpp` added when needed, fixed file names,
  the program's output saved as `.out`, a crashed input run again with the `-g` checks, empty
  inputs skipped, and a separate block for each testcase.
- **Changed:** `.out` and `output.txt` files no longer count as expected answers, and inputs
  such as `input.01.txt` must be named on the command line.
- Checks: 110 tests pass, 40 times in a row, on native Ubuntu. Copies of 40 old solution
  folders ran without a failure, and no source, input or answer in them changed. Not run on
  WSL.

### psh link

- Added `psh link` and `psh new LINK` ([guide](guides/psh.md),
  [record](records/2026-12-28-psh-link-plan.md)). They find a contest or problem in
  ps-checklist, import a missing contest, create the practice record and write `psh.toml`,
  so it is no longer written by hand.
- Before an import, `psh` compares problem titles with known contests and asks, because
  ps-checklist recognizes a contest only by the same judge's link.
- `psh add` no longer takes a problem folder with a solution in a subfolder for a contest.
- Checks: 92 tests pass on native Ubuntu. Also tried on a copy of a real practice folder
  with the full catalog and the live crawler. The import and practice calls were only
  simulated. Not run on WSL.

### Data policy and the online release

- Recorded that all real data lives in the online ps-checklist, and what was
  released there, including 541 problem titles changed to QOJ's, in the [record](records/2026-12-28-ps-checklist-changes-plan.md).
  Recorded the first checks on the new computer in the
  [moving record](records/2026-12-29-moving-computers.md). No `psh` code changed.
- Checks: all 49 `psh` tests pass on WSL and native Ubuntu, and `psh login` and
  `psh push` worked on the public site with a temporary account.

### Records for moving to another computer

- Added a [record](records/2026-12-29-moving-computers.md) of what exists only on
  the old computer and where the work stands. Gathered the agreed `psh run` changes
  and the settled parts of `psh link` in one section each, and saved the user's
  [answers](plans/2026-12-28-running-and-linking.md) behind them.
- Checks: relative links in the edited pages resolve and `git diff --check` is
  clean. No code changed and no tests were run.

## 2026-12-28

### `psh login` and `psh push`

- Added signing in to ps-checklist and saving solution code there as versions.
  The matching ps-checklist changes are in the
  [record](records/2026-12-28-ps-checklist-changes-plan.md). The password is not
  stored, and nothing is uploaded except by `psh push`.
- Until `psh link` exists, the link is written by hand in `psh.toml`.
- Checks: all 49 tests pass on native Ubuntu, and the whole path worked on a
  temporary copy of the ps-checklist database and services. Not run on WSL or
  against the public site, which does not have the storage yet.

### `psh add`

- Added `psh add` for more problems in the current contest. `psh new` now
  always starts a new contest folder. Reasons are in the
  [psh record](records/2026-12-28-psh-plan.md).
- Checks: all 28 tests pass on native Ubuntu. Not run on WSL.

### `psh new` and `psh run`

- Added the `psh` package, its tests and a [guide](guides/psh.md). It replaces
  the `mkdir`, `touch` and `g++` commands typed for each contest. Choices and
  checks are in the [psh record](records/2026-12-28-psh-plan.md).
- Left out on purpose: samples from a URL, waiting for the user's sample
  database, and stress tests, waiting for a Polygon-style design.
- Checks: All 23 tests pass.
  On copies of 40 randomly chosen old solution folders, 39 ran without an error.
  The other (`20251220/FF`) crashes the same way without `psh`. Answers are
  rarely saved there, so this shows that they compile and run, not that they are
  right. Not run on WSL.

### Plans for the three parts

- Added plans for the [training page](records/2026-12-28-training-page-plan.md),
  the [editor page](records/2026-12-28-editor-page-plan.md) and
  [psh](records/2026-12-28-psh-plan.md), and a build order in the
  [initial design](records/2026-12-27-initial-design.md). No code, because the
  plans are not agreed.
- Checks: relative links resolve and `git diff --check` is clean. Sandbox and
  compile measurements in the editor plan were run on the native Ubuntu host
  only.

## 2026-12-27

### Initial statement and design proposal

- Added the user's [initial statement](plans/2026-12-27-initial-statement.md),
  a [second one](plans/2026-12-27-boundaries-and-online-environment.md) on the
  boundary with ps-checklist and an online environment,
  and an open [design record](records/2026-12-27-initial-design.md) with the
  investigation behind it. Wrote the project overview in `AGENTS.md` and the
  `README.md` description from the statement.
- Left out on purpose: the shared conversation's link and personal practice
  statistics, because the repository is public; and code, because the design
  is not agreed.
- Checks: relative links in the edited files resolve; `git diff --check` is
  clean. There is nothing to build or test.

## 2026-12-26

### Repository and recording system

- Added `AGENTS.md` (with `CLAUDE.md` importing it), `README.md`, `.gitignore`
  and the `docs/` tree, at the user's request to set the repository up like
  `connecting-the-dots` and `lifelog`. The recording rules and most
  index pages are theirs, unchanged. The plans and assets indexes are emptied,
  and the project rules in `AGENTS.md` are new.
- Left out on purpose: a project description, because the user has not stated
  the scope yet; code, a language or project file, and a license.
- Checks: relative links in all Markdown files resolve; no whitespace errors
  (`git diff --check`). There is nothing to build or test.
