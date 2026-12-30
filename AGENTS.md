# Working in ps-helper

This file is the working rule set for coding agents. Before changing code or
documentation, read [the current status](docs/STATUS.md) and the
[internal documentation index](docs/README.md). Check current source and tests
before relying on an older plan or report. Read the open record for a topic
before continuing its work.

## Project Overview

ps-helper helps the user with problem solving and competitive programming. It
is planned in three parts: a training page with timers and evidence for each
phase (idea on paper, implementation on paper, code), an online C++ editor page,
and the `psh` command-line tool. See the
[design overview](docs/records/2026-12-27-initial-design.md). The
[initial statement](docs/plans/2026-12-27-initial-statement.md) has the user's
words. Keep later statements as written in [docs/plans/](docs/plans/README.md).

`psh` is Python in `src/psh/`, with no dependencies; so far it has `new`,
`add`, `run`, `login`, `link`, `fetch`, `push`, `config` and `help` ([guide](docs/guides/psh.md)). The two pages
are only planned.

```bash
uv venv --python 3.13 ~/.venvs/ps-helper
VIRTUAL_ENV=~/.venvs/ps-helper uv pip install -e . pytest pytest-xdist
~/.venvs/ps-helper/bin/python -m pytest -q -n 2
```

The tests compile small programs with `g++`. `src/psh/template.cpp` is the
user's own template and does not compile until `MAXN` is filled in.

## Project rules

- **The GitHub repository is public** (checked 2026-12-26). Do not commit
  credentials, private notes or data, or third-party material that may not be
  redistributed.
- The code runs on both hosts, native Ubuntu and WSL. A Python virtual
  environment is `~/.venvs/ps-helper` and a C++ build tree is
  `~/build/ps-helper`, never inside the project.

Keep this file to working rules; put longer material in `docs/guides/` or
`docs/reference/` and link it.

## Documentation and automatic recording

Maintain documentation as part of the work, without waiting for a separate
request. Keep each change and its documentation independently reviewable.

- `docs/README.md` indexes internal documentation. Put procedures and guided
  explanations in `docs/guides/`; put maintained contracts, architecture,
  interfaces, and test or benchmark specifications in `docs/reference/`.
  Review a guide's steps and a reference's claims against current source when
  related behavior changes. State the code version on a guide that deliberately
  explains a specific revision. Rewrite outdated descriptions instead of
  appending project history to a current guide or reference page. Put dated
  work evidence in `docs/records/`, and finished historical plans and reports
  in `docs/archive/`. Keep the user's statements of what to build as
  written in `docs/plans/`, and example source material, such as saved
  conversations, as found in `docs/assets/`; index them in
  `docs/plans/README.md` and `docs/assets/README.md`. Index archived material
  in `docs/archive/README.md`; preserve its original claims as dated evidence
  rather than presenting them as current behavior. Keep only the index, living status, and changelog at
  the root of `docs/`.
- `docs/STATUS.md` is the one living project-wide status. Keep a concise view
  of what exists, what is in progress and what remains open: a few lines per
  item that link to the record holding the detail, and the whole file short
  enough to read in a minute. Rewrite it when those facts change, and link
  every open topic record under "In progress". Move history to the changelog
  or a topic record instead of accumulating it here. Mark unverified claims
  and validation gaps explicitly.
- `docs/CHANGELOG.md` records each meaningful completed code or
  documentation change, newest first, in the same change. State what changed
  and why, the checks actually run, their limits, and important decisions or
  deliberate omissions. Do not add the entry's own commit hash; Git history
  supplies it. Do not reconstruct old changes from memory.
- `docs/records/YYYY-MM-DD-topic.md` holds one substantive topic: a design,
  implementation, audit, validation run or investigation. Start or reuse its
  record automatically when work begins; a multi-day topic stays in one file.
  Include the start date, `open` or `closed` status, and code state. Keep a short
  current `Summary` at the top. Add dated sections for evidence, decisions,
  changes and verification; earlier dated sections are append-only. Correct an
  earlier assessment in a new section that says what it replaces. Close the
  record when the topic is finished and freeze it; follow-up work gets a new
  linked record. An open record whose work has stopped is closed with a
  summary of where it stopped and what remains, and the remainder moves to
  "Open items" in the status. Copy key results into the tracked file instead
  of relying on generated or ignored output. See
  [the record template](docs/records/README.md).
- For a substantive change, update its record as work proceeds, then update
  `STATUS.md` and `CHANGELOG.md` before finishing. For an audit or unfinished
  investigation, update the record and status; add a changelog entry when the
  repository itself changes meaningfully. A spelling or formatting correction
  only needs its affected page. Record failed or unrun checks accurately.
- After documentation changes, check that relative links in the edited files
  resolve and run `git diff --check`. Do not claim a build, test or published
  page was checked when only its source was read.
