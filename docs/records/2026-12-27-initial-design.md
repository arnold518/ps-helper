# Initial design

Started: 2026-12-27. Status: open. Code state: `main` at `43c52ac`, no code.

## Summary

Three parts, for the [initial statement](../plans/2026-12-27-initial-statement.md):
the [training page](2026-12-28-training-page-plan.md), the
[editor page](2026-12-28-editor-page-plan.md) and
[psh](2026-12-28-psh-plan.md). They share one record, the attempt. The plans
wait for the user's agreement; the build order is in the last section. Earlier
sections show how the design got here and are partly replaced.

## 2026-12-27 — Investigation

Existing solutions, in the local practice folder (outside this repository):

- 56 dated folders (`YYYYMMDD/AA/main.cpp`), 282 problem folders whose
  `main.cpp` is over 300 bytes. No source file contains a problem URL.
- 268 problem folders hold a nonempty saved input. The usual name is `in`,
  with `1.in` in recent folders. Expected outputs are rarely saved.

Identifying them, measured with one-off scripts that read the ps-checklist
local database and statement library without changing them:

| Signal | Folders identified |
| --- | --- |
| Saved input equals a sample in the statement library (6,133 statements) | 35, of which 32 to one problem |
| A judge submission from 30 s before to 5 min after `main.cpp` was last saved | 99 |
| Either | 110 |
| Either, plus the other letters of a contest confirmed by two folders | 117 of 282 |

- Where both signals exist and the problem is in the catalog they agree on 21
  of 22 folders. `20250921/AA` disagrees and was not investigated.
- Submission-time matches begin with folder `20250919`. Why earlier folders
  have none was not established.
- Only 58 of the 99 submission matches are problems in the ps-checklist
  catalog, so a catalog UUID cannot be the only identity.
- Contest matches were not checked by hand.

World Finals sample files:

- The [2024 World Finals technical notes](https://docs.icpc.global/wp-content/uploads/2024/08/2024-TechNotes.pdf)
  say samples are in `samps` under the Desktop directory. They do not give
  file names. The judges' C++ options are `-x c++ -g -O2 -std=gnu++20 -static`.
- The [Kattis legacy package format](https://kattis.com/problem-package-format/spec/legacy.html)
  uses `.in` and `.ans` in `data/sample/`. No actual World Finals package was
  opened, so its base names (`1`, `sample-1`, ...) are unverified.

The shared ChatGPT conversation could not be read: the server returns a page
without the conversation text.

## 2026-12-27 — Proposed design

- **Identity**: the canonical judge URL, plus the ps-checklist UUID when the
  catalog has the problem.
- **Registration**: per contest folder, not per file. One contest URL maps
  `AA` to A, `BB` to B, and so on; single folders can override it.
- **Solutions repository**: separate from this one. The practice folder stays
  the scratch area; saving copies the source and a small metadata file.
  Problem statements and saved judge data are not copied, because they may not
  be redistributable.
- **CLI**: create a contest folder, build and run against every sample, stress
  test, record phase times, save. The name must not be `ps`, which is a system
  command.
- **Samples**: write `1.in` and `1.ans`; also read `in`, `in1`, `*.out` and
  `input.01.txt`, which existing folders use.
- **AI debugging**: AI writes a brute force and a generator, and the CLI runs
  them to find a counterexample, so the result does not depend on the AI being
  right about the bug. Off during live contests.
- **Training log**: three phase times, evidence files, first-submission result
  and a cause for each failed submission. Photos and audio stay out of the
  public repository unless chosen.
- **Write-ups**: drafts in the existing `ps-notes` solution template, reviewed
  by the user before publication.

Open questions at this point: whether the solutions repository is public, whether to import
the old folders first or start with new ones, and the content of the shared
conversation.

## 2026-12-27 — Boundary with ps-checklist (proposal)

The user is deciding between merging the projects and splitting
responsibilities, and plans a code-server environment for problem solving.

What ps-checklist holds per user, from its documentation and local database:
status per problem (0-3), one dated practice record per contest, synced judge
submissions, difficulty votes and a notes feature. Its `practice_attempts` and
`problem_notes` tables have no rows locally, and no problem has status 3
(Reviewed). It is a hosted service with accounts for several users.

Proposed, not decided: keep two projects with one owner for each fact.

- ps-checklist owns the catalog, submissions, status and contest dates.
- ps-helper owns the work: code, phase times, evidence, failure causes,
  repeated attempts and write-ups. It reads status and never stores its own.
- ps-helper writes back a practice record when a contest folder is created,
  and Reviewed when a write-up is finished.
- The join key is the judge URL, with the catalog UUID when there is one.
- The online environment belongs to ps-helper, as a prepared workspace with
  the same CLI in its terminal. Runs need time and memory limits. A browser
  extension that posts samples to localhost does not reach a remote server.

Open: whether anyone besides the user will use the environment. That would
require isolating each user's programs.

## 2026-12-27 — Boundary, second proposal

Replaces the split in the previous section, which the user found unclear. It
divided one problem's history between two projects and needed syncing both ways.

Proposed, not decided: divide by role instead of by kind of information.

- ps-checklist is the record and the place to view it: catalog, status,
  practice records, and also attempts, phase times, failure causes, notes and
  evidence.
- ps-helper is the tools: CLI, tests, timer, AI help and the online
  environment. It sends results to ps-checklist and keeps no history of its
  own beyond a queue for working offline.
- Source code lives in the solutions repository, linked from the record.

ps-checklist already has accounts, private file storage, notes and an unused
`practice_attempts` table that ties a problem to a practice session. It would
need: more than one practice record per contest, a login for the CLI, and a way
to add problems missing from the catalog (41 of the 99 submission matches).

## 2026-12-28 — Code storage and repositories (proposal)

The user asked whether a new repository is worth it, since ps-checklist has a
database per user and could export or sync to GitHub. Proposed, not decided;
this replaces the separate solutions repository as the home of the code and
the choice to keep two projects:

- Solution code is stored in ps-checklist with the attempt it belongs to.
- GitHub gets a generated, one-way export of entries marked public. It is
  never edited by hand and can be rebuilt. The export runs on the user's
  machine, so the hosted service holds no GitHub credentials.
- The tools become a folder in ps-checklist, because most features would
  change the CLI and the database together. This repository would then be
  retired and its planning documents moved.

## 2026-12-28 — Training page and online editor (proposal)

The user asked whether the timers, evidence collection and online editor need
a new website. Proposed, not decided:

- The timer and evidence upload become a separate page of the ps-checklist
  site for one attempt at one problem, sharing its accounts and database. The
  same page on a phone takes the photos and audio.
- The editor stays a separate code-server on the user's machine, opened by a
  link from that page in a new tab. The hosted site is static and cannot run
  programs.
- Phase start and end times are stored on the server, not counted in the
  browser. Uploads and the editor link are limited to the user at first.

## 2026-12-28 — Editor in the page instead of code-server

Decided by the user: the online editor must work like an online C++ IDE;
code-server is too much. This replaces the code-server parts of the earlier
sections. Proposed for it, not decided:

- An editor, test panel and run button inside the Training page. No file tree,
  terminal or extensions.
- A small runner on the user's machine compiles and runs the code in a sandbox
  with no network and with time and memory limits. The alternatives are a
  compiler running in the browser or a third-party execution service.
- Stress tests and AI debugging use the same runner. The CLI is then needed
  only for solving in local folders.

## 2026-12-28 — Two pages, and the runner

Decided by the user:

- Code runs through a runner on the user's machine.
- The timers and evidence collection are one page. The code editor, with a
  terminal that has `psh` installed, is a separate page. This replaces the
  single page without a terminal in the previous section, so the CLI is needed
  from the start.

Proposed, not decided:

- The files on the machine are the only copy being edited. The editor's Run
  button calls the same `psh run` as the terminal.
- The editor works without a training attempt. When one is active for the
  problem, `psh` adds its events and code to it.
- The terminal runs in a container that sees only the practice folder.
  Solutions run inside it without network and with time and memory limits.
- The runner is reached over a private network, not the public internet.

## 2026-12-28 — Three plans and build order

The user confirmed three parts and asked for plans. Two proposals change:

- The machine serves the editor page itself instead of ps-checklist. The
  reason is in its plan.
- With that, this repository is worth keeping for the editor page and `psh`,
  which share one package and never deploy with the site. The training page and
  the attempt belong to ps-checklist. This replaces the proposal to retire
  this repository.

Proposed order, each step usable alone:

1. `psh new`, `run` and `stress`, with no server.
2. The attempt in ps-checklist, then `psh login`, `link` and `save`.
3. The training page.
4. The editor page.
5. Export to GitHub.
6. AI help, import of old solutions, and write-up drafts for `ps-notes`.

[Topic records](README.md)
