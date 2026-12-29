# Status

Updated: 2026-12-29.

This is the living project-wide view. Rewrite it when the implementation or
work state changes. Keep dated decisions and validation results in
[topic records](records/README.md), and completed changes in the
[changelog](CHANGELOG.md). Working rules are in [AGENTS.md](../AGENTS.md).

## What exists

- The documentation and recording system, taken from `lifelog` and
  `connecting-the-dots`.
- The [initial statement](plans/2026-12-27-initial-statement.md) of what to
  build.
- `psh new`, `add` and `run` ([guide](guides/psh.md)), tested on native Ubuntu
  and WSL.
- `psh login` and `push`, which save code to the online ps-checklist.
- `psh link` and `psh new LINK`, which connect folders to ps-checklist and import missing
  contests. The import has not been run with a signed-in account.

## In progress

The user chose to start with psh. The two pages wait for their agreement.

- [Initial design](records/2026-12-27-initial-design.md): overview, decisions
  so far and build order.
- [Training page](records/2026-12-28-training-page-plan.md): timer and evidence
  in ps-checklist, and the attempt record all parts share.
- [Editor page](records/2026-12-28-editor-page-plan.md): online C++ IDE with a
  terminal, running code on the user's machine.
- [psh](records/2026-12-28-psh-plan.md): the command-line tool. Next: samples
  from the database the user is preparing, then Polygon-style stress tests.
- [psh link](records/2026-12-28-psh-link-plan.md): built. Next in the same record is
  `psh fetch`, for samples and graders, which needs storage in ps-checklist.
- [ps-checklist changes](records/2026-12-28-ps-checklist-changes-plan.md):
  code storage, repeated practice, and notes and solutions on the site are online.
  To do: moving the crawler. Sample storage comes later.
- [Moving to another computer](records/2026-12-29-moving-computers.md): what Git
  does not carry, and where the work stands. Start here on the new computer.

## Open items

- The agreed `psh run` changes in the [psh record](records/2026-12-28-psh-plan.md)
  are not built.
- The old computer's ps-checklist database refuses new migrations, because its
  history lists three that are not in the repository.
- The online ps-checklist database has the user's records; the user checked the
  old computer for anything more. The new practice folder is a partial copy without
  file times, which matters only for importing old solutions
  ([record](records/2026-12-29-moving-computers.md)).
- The sample file names inside a real World Finals package are unverified.
- The shared conversation about the training process could not be read.
