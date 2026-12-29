# Moving to another computer

Started: 2026-12-29. Status: open. Code state: `main` at `fe460b2`.

## Summary

The user is moving to a new environment. Both repositories are pushed, but the
practice folder, the local ps-checklist database and all keys exist only on the
old computer. Close this record when they have been copied and checked.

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

[Topic records](README.md)
