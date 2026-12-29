# ps-checklist changes plan

Started: 2026-12-28. Status: open. Code state: ps-helper `main` at `43c52ac`;
ps-checklist `beta` at `cbfc188` when planned, built in `38deb91`.

## Summary

What ps-checklist needs so that `psh` can save code. The solutions table and
repeated practice are in the online database, and the site's notes and solutions
panel, the API and `psh push` work online. Still to do: moving the crawler.
Sample storage and the training tables come later.

## 2026-12-28 — What was checked

- The public site, its API and its crawler answered. Its Supabase project
  allows email and password sign-in only.
- The local database has the migrations up to `20261128080000`; the repository
  has four later ones, all for admin catalog functions. The migration level of
  the public database was not checked.
- `practice_attempts` is empty, needs a practice record, and loses its rows
  when that record is deleted.
- No code was found that moves notes or progress when two problems are merged.

## 2026-12-28 — Proposed changes

**Login: none.** `psh login` asks for email and password, sends them to
Supabase over HTTPS as the site does, and stores only the session. This
replaces the return address described in the
[psh link plan](2026-12-28-psh-link-plan.md).

**Solution code.** New table `user_data.solutions`: owner, problem, optional
contest, optional practice record, version number, files as names and text,
content hash, time.

- Stored in Postgres, not R2 as notes are. The files are small, and one write
  cannot leave a row without its text. This replaces the earlier suggestion.
- Versions are only added. Sending the same content as the latest version adds
  nothing, so a retry is safe.
- Deleting a practice record clears the reference and keeps the code.
- Only the owner can read or delete it, by the same row policies as notes.
- Limits: 10 files and 256 KB in one version.

API, on the hosted Worker and the local server: save a version, list a
problem's versions, read one, delete one.

**Repeated practice.** One record per contest and date. The constraint, the
judge sync function, the check in `src/state.js` and the message in
`storage/app.py` change together.

**Code view.** A button beside a problem's note shows saved versions,
read-only.

## Order and checks

1. Storage and API with tests, on the local database.
2. Repeated practice with tests.
3. Code view.
4. Public release, each step approved by the user: back up the public
   database, apply migrations, deploy the Worker, then publish the site.

Tests: another account cannot read the code; a repeated save adds no version;
deleting a record keeps the code; a second date works and the same date is
refused; judge sync still adds no duplicate; the existing suites still pass.

Later: samples and graders for `psh fetch`, the training tables, marking
solutions public for export.

## 2026-12-28 — Implementation

The user accepted the plan and asked for `psh login`, `psh push` and the
database. Built:

- ps-checklist: migrations `20261228000000_solutions.sql` and
  `20261228010000_repeated_practice.sql`, the four calls on the Worker and the
  local server, and the matching duplicate check on the site.
- ps-helper: `account.py` and `push.py`. `psh link` does not exist yet, so
  `psh push` reads a `contest` or `problem` link that the user writes in
  `psh.toml`, the file `psh link` will write.

The earlier plan speaks of a button beside a problem's note. That was wrong:
ps-checklist has a notes API but no notes interface.

Checks:

- 49 `psh` tests pass, 21 of them new. The ps-checklist Worker, frontend and
  17 storage-related suites pass, and two new suites, on temporary PostgreSQL
  containers where they need a database.
- A temporary copy of the local database, with real Supabase sign-in and
  PostgREST and the Worker code run by Node: sign in, wrong password, save, save
  again, unchanged code, session renewal, two dates for one contest, and code
  kept after its practice record was deleted. The local server's routes were
  checked on the same copy. The copy was then removed.
- Not checked: the Worker on Cloudflare or under `wrangler dev`, which needs
  Node 22; the public site; WSL.

The migrations are not on the existing local database. `supabase migration up`
refuses there: its history lists three November migrations that are not in the
repository. Nothing was changed; the user must decide.

To do, also in ps-checklist's `docs/todo.md`:

- Show saved solutions and notes on the site. Recommended, not decided: edit
  notes there as well, and keep them out of `psh`.
- Release: back up the public database, migrate, deploy the Worker, publish.

## 2026-12-29 — Before the release

- Pushing ps-checklist's `beta` publishes the site, whose check now allows a second
  practice record for a contest. The public database and API are not updated, so the
  server still refuses one until the release. Nothing else on the site changes.
- The public database's migration list must be read before anything is applied; the
  three November migrations missing from the repository may be there too.
- Unknown: whether the public database holds the practice records made on the local
  one after its last export on 2026-11-21. If not, they need their own transfer,
  because `deploy_database.py restore` accepts only an empty database.
- The steps are in ps-checklist's
  [to-do page](https://github.com/arnold518/ps-checklist/blob/beta/docs/todo.md).

## 2026-12-29 — Policy and the online release, first part

The user accepted a policy and asked for all of it to be done: all real data is
online, local databases are disposable copies, code goes up and shared data comes
down. It is ps-checklist's guide `docs/guides/data.md`. Notes are therefore edited on
the site and stay out of `psh`.

- **Backup**: a new script copies the online database and notes. The copy was
  restored into a temporary database with equal counts.
- **Online database**: 47 migrations were applied, and none is unknown to the
  repository. After a rehearsal on the restored copy, the two of 2026-12-28 were
  applied. The 285 practice records, 1,460 contests and 9,630 problems remained.
- **Held back**: two November migrations that would change 541 problem titles.
  The user decides.
- **Site**: the problem panel shows and edits the note, and lists saved code with
  copy and delete. Checked in Chromium against the local database: saving, safe
  display, drafts, two tabs in conflict, deletion, and a second account.
- **Not done**: the API deployment needs the user's Cloudflare login, and the site
  is published only after it. `psh push` was not tried online. The crawler and any
  extra data are on the old computer.
- Correction: `npm run worker:deploy` uses placeholder settings. Use the private
  configuration named in the guide.

## 2026-12-29 — Released

- The API was deployed and the site published. Compared with the previous API
  version, only the solution routes are new. The live API had two admins and the
  private settings file one, so the file was corrected first.
- Checked online with a temporary account, deleted afterwards: `psh login`; `psh push`
  saving, repeating without a new version, and saving a change; two dates for one
  contest; the practice record linked to the code; and the solutions and note panels
  in Chromium. Row counts returned to those before the test.
- Left: the 541 titles, and moving the crawler from the old computer. When the API
  refuses a repeated date it gives only a general message; the site itself checks first.

## 2026-12-29 — Titles

The user chose to apply the two migrations held back above. After a fresh backup, 541
problem titles changed online from the BOJ form to the QOJ form. No other part of any
problem changed, and the public catalog shows all 541. No migration is pending.

The larger one first failed and was rolled back whole: `deploy_database.py` misplaced its
own entry when a title held the joined letter `ﬁ`. Fixed in ps-checklist with a test.

[Topic records](README.md)
