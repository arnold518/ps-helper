# Status

Updated: 2026-12-30.

This is the living project-wide view. Rewrite it when the implementation or
work state changes. Keep dated decisions and validation results in
[topic records](records/README.md), and completed changes in the
[changelog](CHANGELOG.md). Working rules are in [AGENTS.md](../AGENTS.md).

## What exists

- The documentation and recording system, taken from `lifelog` and
  `connecting-the-dots`.
- The [initial statement](plans/2026-12-27-initial-statement.md) of what to
  build.
- `psh new`, `add` and `run` ([guide](guides/psh.md)). The present `run`, with graders,
  fixed file names and crash checks, was tested on native Ubuntu only.
- `psh login` and `push`, which save code to the online ps-checklist.
- `psh fetch`, which gets samples, graders and problem details from it.
- `psh config` and `psh help`.
- `psh link` and `psh new LINK`, which connect folders to ps-checklist and import missing
  contests. The import was run with a local account, not yet online.

## In progress

`psh` is finished for now. The two pages wait for the user's agreement.

- [Initial design](records/2026-12-27-initial-design.md): overview, decisions
  so far and build order.
- [Training page](records/2026-12-28-training-page-plan.md): timer and evidence
  in ps-checklist, and the attempt record all parts share.
- [Editor page](records/2026-12-28-editor-page-plan.md): online C++ IDE with a
  terminal, running code on the user's machine.
- [ps-checklist changes](records/2026-12-28-ps-checklist-changes-plan.md):
  code storage, repeated practice, and notes and solutions on the site are online.
  So are samples, problem types and graders. To do: moving the crawler.
- [Moving to another computer](records/2026-12-29-moving-computers.md): what Git
  does not carry, and where the work stands. Start here on the new computer.

## Open items

- The crawler on the old computer needs `git pull` and a restart, for samples from QOJ, oj.uz and
  DOJ ([record](records/2026-12-28-psh-link-plan.md)).
- Seven oj.uz packages have no usable grader, such as JOI18_airline and IOI10_maze.
- `psh stress`, and AI help to write its generator, validator, checker and brute force
  ([record](records/2026-12-28-psh-plan.md)). Other planned commands there are not built either.
- `psh` since 2026-12-29 was tested on native Ubuntu only, not on WSL.
- The old computer's ps-checklist database refuses new migrations, because its
  history lists three that are not in the repository.
- The online ps-checklist database has the user's records; the user checked the
  old computer for anything more. New contests go in `/srv/workspace/ps`. The partial
  copy of the old practice folder was put in the trash; importing old solutions needs the
  original on the old computer
  ([record](records/2026-12-29-moving-computers.md)).
- The sample file names inside a real World Finals package are unverified.
- The shared conversation about the training process could not be read.
