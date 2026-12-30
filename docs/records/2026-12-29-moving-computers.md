# Moving to another computer

Started: 2026-12-29. Status: open. Code state: `main` at `fe460b2`.

## Summary

The user is moving to a new environment. Both repositories are pushed, but the
practice folder, the local ps-checklist database and all keys exist only on the
old computer. On the new one, the native Ubuntu database holds nothing entered
by hand, so nothing in it needs moving. The user's records are online, and the user
checked the old computer for anything more. The practice folder is a partial copy, and nothing
planned next needs the rest. See the last section.

## 2026-12-29 — What Git does not carry

- **The practice folder** (`~/arnold/ps`, 361 `.cpp` files, 44 MB) is in no
  repository. It is the only copy of the solutions that this project is about.
- **ps-checklist's local data**: database, archive, keys and judge logins. The
  list and steps are in its
  [moving guide](https://github.com/arnold518/ps-checklist/blob/beta/docs/guides/moving.md).
- **Its nightly backup is broken.** It has failed since 2026-12-27, because the code
  now reads `local/files` and the files are still in `storage/output/archive`. The
  last good snapshot, of 2026-12-26, contains the practice records; their number
  equals the current one. Nothing was repaired.
- **Agent conversations and settings** in `~/.claude`. Decisions from them that
  matter here are in the records and plans; the agent memory for this project is
  empty.
- `psh` has no saved session or settings on the old computer, so nothing of it
  needs copying.

## Setting up the new computer

1. Clone the repository and install `psh` as in the [guide](../guides/psh.md). On
   the old computer it was never linked into `~/.local/bin`.
2. Run the tests: `~/.venvs/ps-helper/bin/python -m pytest -q -n 2`. If the new
   computer uses WSL, that is the first run there.
3. Copy the practice folder and set `practice` in `~/.config/psh/config.toml`.
4. Follow the ps-checklist moving guide.

## Where the work stands

- Built: `psh new`, `add`, `run`, `login`, `push`, and the ps-checklist storage.
- Next, in the order recommended to the user, not decided: release the
  [storage](2026-12-28-ps-checklist-changes-plan.md), then
  [`psh link`](2026-12-28-psh-link-plan.md), then the agreed
  [`psh run`](2026-12-28-psh-plan.md) changes.
- Do not build anything planned until the user asks for it. They work feature by
  feature: explanation, their feedback, plan, then a separate request to build.

## 2026-12-29 — First check on the new computer (WSL)

Read-only, except that ps-checklist's `beta` was rebased onto `origin/beta`: nine
local commits, all of them for the Markdown library, had not been pushed.

- **Tests**: all 49 `psh` tests pass on WSL with g++ 15.2 and Python 3.13, run on a
  temporary copy. `psh` is not installed here.
- **Practice folder**: `/srv/workspace/practice` has 23 dated folders up to
  `20251220` and 166 `.cpp` files; the old computer has 361. Every file's
  modification time is 2026-12-24, so the original times are lost in this copy.
  Matching by submission time, which identified 99 of the 282 old solutions in the
  [initial design](2026-12-27-initial-design.md), needs them. Copy the folder again
  with `rsync -a`, and do not delete the original before checking the times.
- **ps-checklist database**: a fresh one, with 3 contests, 4 problems, no accounts
  and no practice records. It has every migration in the repository except the two
  of 2026-12-28, and none of the three unknown November ones.
- **ps-checklist files**: `local/files/` has 5,936 files. The backups folder and
  `crawler/credential.json` are absent.
- Not checked: whether `local/files/` is complete, and the SQL test of solution
  storage, which was skipped here.

## 2026-12-29 — The database is on native Ubuntu

Replaces the database and backup findings of the previous section, which hold only
for WSL. Docker volumes are separate on each host.

- **Database on native Ubuntu**: 1 account, 1,460 contests, 9,630 problems and 283
  practice records, the latest dated 2026-12-10. Whether it equals the old
  computer's was not compared.
- **Migrations**: 49 applied. The two of 2026-12-28 are missing, and the unknown
  November ones are not in the history.
- **Backup**: the nightly timer works here. The last snapshot, of 2026-12-29 17:35
  KST, covers 5,936 archive files. No restore was tried.
- **Practice folder**: `psh` works on new folders without the old ones. The full
  folder is needed only for the later import of old solutions, so copying it can
  wait as long as the original is kept.

## 2026-12-29 — What the new local database holds

Adds to the previous section, whose 283 practice records are not hand-entered.

- The account and all 283 practice records were created on 2026-12-24. The number
  equals the contests imported by judge sync, so they came from the linked judge
  accounts and can be fetched again.
- No manual statuses, notes, difficulty votes, attempts or admin drafts. There are
  8,811 synced submissions and one preferences row.
- The main list, 1,054 contests and 6,253 problems, is identical to the public
  site's, compared through its public API. The 406 other local contests were not
  compared.
- Not checked: accounts and personal data online or on the old computer.
- Another machine runs the public site's crawler: the API reported it online at
  18:33 KST and it does not run here.

## 2026-12-29 — A new practice folder

The user made `/srv/workspace/ps` for new contests and moved the partial copy,
`/srv/workspace/practice`, to the trash. On native Ubuntu, `~/.config/psh/config.toml` now
names the new folder, and `psh new` was checked with it. WSL needs its own settings file.
The later import of old solutions therefore needs the original on the old computer.

[Topic records](README.md)
