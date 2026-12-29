# psh link plan

Started: 2026-12-28. Status: open. Code state: planned at `fe460b2`, `psh link` built on `604c1e1`; `psh fetch` is not built.

## Summary

`psh link` tells `psh` which contest or problem a folder is, through
ps-checklist. `psh fetch` later brings in samples and graders under the standard
names that [`psh run`](2026-12-28-psh-plan.md) expects. `psh login` and
`psh push` are built, and so are `psh link` and `psh new LINK`; the last section says how
they differ from the plan. `psh fetch` still needs a design in ps-checklist; the section
before it has the proposal.

## 2026-12-28 — Investigation

Identity, from the local ps-checklist catalog (1,314 contests, 8,930 problems):

- No judge link belongs to two problems, so a link identifies a problem.
- 335 problems have no judge link. 57 problems are in several contests.
- 7,831 of 8,069 contest labels are one letter. 78 look like `A1`, 65 are
  numbers and 95 are other forms.
- 41 of 99 solutions matched by submission time are not in the catalog, so a
  link outside it must work too.

Samples in the 6,133 library statements, by a rough text check:

| Form | Statements |
| --- | --- |
| Clear input and output pair | 1,163 |
| Code blocks, no clear pair | 1,405 |
| Whole statement as raw PDF text | 2,883 |
| HTML only, or none found | 682 |

ps-checklist's fetchers already read samples from judge pages.
[Competitive Companion](https://github.com/jmerle/competitive-companion), a
browser extension, sends the name, link, limits and samples of the open page
to a program on the same computer. Its supported sites are listed in its
README.

## 2026-12-28 — Proposed design

Three separate steps, so that a failure in one does not undo another:

1. **Identify.** `psh link <contest or problem link>`. In a contest folder it
   maps labels to folders; in a problem folder it links that one. It shows the
   mapping before writing. The result goes in `psh.toml`, by link, with the
   catalog ID when known.
2. **Collect.** Use the first source that has files: the coming sample
   database, a package from oj.uz, the judge page, a zip or folder given by
   the user. Each source is a small reader that returns inputs, answers,
   graders and limits. Identification stands even if nothing is found.
3. **Unify.** Write `1.in`, `1.ans`, `grader.cpp` and headers. Record solution
   files, fixed file names, limits and task type in `psh.toml`.

Safety: never replace a file with other content. A template that was not
changed and an empty `1.in` may be replaced. Inputs without an answer get no
`.ans`. Running it twice gives the same result.

## 2026-12-28 — Linking through ps-checklist (plan)

Decided by the user: plan linking first, take contests and problems from
ps-checklist, add those from other judges as its practice records do, and keep
the result there.

What exists, read from the source of ps-checklist (`beta`, `cbfc188`):

- Its site adds a contest in three calls: queue a fetch
  (`/enqueue/fetch/{cf,atcoder,doj}/contest`), import the finished job
  (`/user/import`), create the record (`/user/practice`, contest and date). The
  hosted and local servers both have them. `psh` can make the same calls.
- Import works for Codeforces including gyms, AtCoder and DOJ. QOJ and oj.uz
  contests enter through admin review. BOJ has no contest import.
- Judge sync already creates practice records for confirmed live contests.
- A record needs a contest, and each contest can have only one per user.
- Hosted imports wait in a queue when the crawler is offline.

Proposed:

1. `psh link LINK` looks the link up in the catalog and the user's own list.
   If it is missing and the judge can be imported, import it.
2. `psh link` alone offers the practice records with the folder's date.
   `psh link WORDS` searches titles.
3. Show the folder mapping and ask before saving.
4. Create the practice record with the folder's date, or use the existing one.
5. Write catalog IDs and links to `psh.toml`. ps-checklist stays the owner;
   the file only lets `psh` work offline.
6. A problem folder links to one problem and creates no practice record. A
   problem that ps-checklist cannot add yet keeps only its link, and
   `psh link` can be repeated later.

Needed in ps-checklist: a login for `psh`, and more than one practice record
per contest.

## 2026-12-28 — `new`, `link` and `fetch` (plan)

Agreed with the user: one job per command. `psh new` creates folders,
`psh link` connects them to problems in ps-checklist, `psh fetch` gets samples
and graders. `psh new LINK` runs all three. Collecting and unifying files,
described under `psh link` above, moves to `psh fetch`. Linking an old folder
adds no samples or graders. `psh fetch` can be repeated and only adds what is
missing.

Proposed for `psh fetch`, not decided: it talks only to ps-checklist, which
returns stored files or fetches from the judge, and keeps what it found. The
alternative, `psh` reading judges itself, would duplicate the fetchers and need
judge logins on every machine.

What ps-checklist lacks for this: a place to store samples and graders,
keeping the samples its problem fetchers already read, and downloading
packages. The hosted site can fetch
single problems from DOJ, and from BOJ for admins. For Codeforces and AtCoder it
only fetches whole contests; the local server's fetchers also read problems.

Which ps-checklist server `psh` uses is a setting, so the public site and the
local one both work.

## 2026-12-28 — Changes needed for `psh link` (plan)

From the source of ps-checklist and its local database; nothing was changed.

psh:

- `psh login`: sign in through the browser and keep the session in a private
  file outside the project.
- `psh link` and `psh new LINK`: read `/api/user/state` once, which returns the
  catalog, the user's saved contests and the practice records. Import a missing
  contest with the existing calls. Keep a copy for offline use.
- Compare links in one normal form. Match folders to labels by name, show the
  mapping, ask, create the practice record, then write `psh.toml`.

ps-checklist, required:

- Allow the `psh login` return address in the hosted Supabase settings. The
  hosted API already accepts a signed-in user's token without a browser origin.

ps-checklist, for repeated contests only:

- Replace the `one_practice_per_contest` constraint with one record per
  contest and date.
- `import_judge_participation` relies on that constraint in its `ON CONFLICT`
  clause and would fail without it. Make it skip a contest that has a record.
- Change the check in `src/state.js` and the message in `storage/app.py`.

This corrects the earlier note that both servers work by changing a setting.
The local server signs in with cookies, the public one with tokens, so the
local one needs extra work in `psh`. Proposed: the public site first.

Not verified: the hosted Supabase settings, and whether the public site holds
the same practice records as the local database.

## 2026-12-28 — Saving code with `psh push` (plan)

The user requires that linking also leads to saving code, not only practice
records, and asked whether `psh commit` or `psh push` is needed.

Proposed, not decided: one command, `psh push`, and no `psh commit`. It sends
the solution files of linked folders to ps-checklist, skips an unchanged
template and unchanged code, and keeps each changed push as a version. It sends
no samples, outputs or graders. `psh export` stays separate and writes chosen
solutions to the public GitHub repository.

ps-checklist has a `practice_attempts` table but no place for code. Its synced
submissions hold verdicts and times, not code. Its notes already use the
needed pattern: text in R2 and a version row in Postgres. The practice folder
has 361 `.cpp` files, 0.56 MB in total and 8 KB at most, so size is no problem.

`practice_attempts` is empty and does not fit as it is: it requires a practice
record, so a single problem could not be saved, and deleting the record deletes
its attempts. Proposed: saved code belongs to the user and the problem, with
the practice record optional, and deleting a record keeps the code.

Agreed by the user on 2026-12-28: `psh push` as proposed, with code saved only
when the user runs it, not automatically by `psh run`.

## 2026-12-29 — What is settled

- Settled with the user: one job per command; linking goes through ps-checklist
  and keeps the result there; `psh fetch` unifies names; `psh push` saves code only
  when typed.
- Start with the public site. `psh login --site` also accepts another address,
  but the local server signs in with cookies, which `psh` does not support.
- Proposed and not objected to: the numbered steps under "Linking through
  ps-checklist", and `psh fetch` talking only to ps-checklist.
- Until `psh link` exists, `contest` or `problem` is written by hand in `psh.toml`.
  `psh link` must write the same keys, which `src/psh/push.py` reads.
- Reusable from `src/psh/push.py`: comparing links, finding a contest or problem
  in `/api/user/state`, matching folder names to labels, and choosing the practice
  record within a day of the folder's date.

## 2026-12-29 — Is the plan strong enough? (investigation)

The user wants contests that are not in ps-checklist, such as new Codeforces ones, added
and their problems registered. Checked against ps-checklist `beta` at `e4c5bfa`; no code
changed and nothing was imported.

Adding a contest is already possible with the released API: queue a fetch, then
`/user/import`, which creates the contest and every problem with its own ID and saves the
contest for the user. It covers Codeforces contests and gyms, AtCoder and DOJ. The local
readers were run on real pages and took 0.2 to 4.2 seconds each:

| Page | Result |
| --- | --- |
| Codeforces 2050, gym 105789, AtCoder ABC 380 | Complete problem lists |
| A problem of each | Samples found |
| QOJ 8674 | Samples, and an attachments link |
| oj.uz `IOI22_fish` | No samples; a link to the package `fish.zip` |

Gaps in `psh link`:

- **Duplicates.** The import finds an existing contest or problem only by the same
  judge's link. In the local copy, 802 of 1,460 contests have a QOJ link and no Codeforces
  or AtCoder link. Importing the gym copy of one would create a second contest and second
  problems, and split statuses and code between them.
- **Problem links.** There is no import for one problem. For Codeforces and AtCoder the
  contest is in the link, so `psh` can import that.
- **Waiting.** An import needs the crawler running. Folders must be created anyway, and
  linking finished later. A contest whose problems are not published yet cannot be
  imported.
- Missing QOJ and oj.uz contests still go through admin review. The crawler has no
  Codeforces login, so private and group contests are not expected to work.

Gaps in `psh fetch`: the public API can queue only whole contests for Codeforces and
AtCoder, and nothing for QOJ or oj.uz problems. Imports drop samples, and there is no
place to keep samples or graders.

Proposed, not decided:

1. Before importing, look for a catalog contest with a similar title and ask whether it is
   the same. If so, use it and import nothing.
2. `psh fetch` stage 1: ps-checklist reads a problem's samples through the crawler and keeps
   them privately by problem ID. `psh` writes `1.in` and `1.ans`. A statement that exists
   only as PDF gives none.
3. Stage 2: grader packages from oj.uz, then QOJ attachments, which may need the login.

## 2026-12-29 — `psh link` built

The user agreed to the behavior and the folder rules, now in the [guide](../guides/psh.md),
and asked for it to be built. The code is `src/psh/link.py`, with the folder rules in
`folders.py`.

Differences from what was described:

- **Finding duplicates** uses problem titles, not contest titles, which often differ
  completely between judges. Measured on 14 contests that have both a QOJ and a Codeforces
  link: 12 share at least 90% of their titles, and two old NWERCs 40% and 20%. The best
  match among other contests was 11%. `psh` asks from 30%, so it misses some, such as
  contests with translated titles. Two ordinary rounds of one judge are never compared,
  since divisions share problems.
- **Folder rules**: a folder without a date that has its own `main.cpp` is a problem, even
  with solutions in subfolders. Otherwise `mock-3/AA` with `brute/main.cpp` would be a
  contest.
- **Shared links**: 31 contests have only an official link that others also have. Their
  ps-checklist ID is written in `psh.toml`.
- A link that the judge says does not exist is refused and not saved.

Verification: all 92 tests pass on native Ubuntu. With a copy of a real practice folder,
the full catalog and the live crawler, through its guest access: a known gym, a title
search, a QOJ contest found from its gym copy, a new Codeforces round, a contest that does
not exist, and an AtCoder problem. The import and practice calls were simulated there, to
leave the real data alone. The practice call had worked online for `psh push`; the import
call has not been run from `psh`. Not run on WSL.

[Topic records](README.md)
