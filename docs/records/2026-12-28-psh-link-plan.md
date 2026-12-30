# psh link plan

Started: 2026-12-28. Status: closed 2026-12-30. Code state: planned at `fe460b2`, `psh link` built on `604c1e1`, `psh fetch` on `f2cbc0e`.

## Summary

`psh link` tells `psh` which contest or problem a folder is, through
ps-checklist. `psh fetch` brings in samples, graders and problem types under the standard names
that [`psh run`](2026-12-28-psh-plan.md) expects. Both are built and work online. ps-checklist
stores the data, and reads the judge's page when it has no samples. Time and memory limits are
not stored. Left for later, in the open items of the [status](../STATUS.md): new code for the
crawler on the old computer, and seven oj.uz packages without a usable grader. Earlier sections
describe proposals that later ones replace.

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

## 2026-12-30 — `psh fetch`: where samples can come from (investigation and plan)

Nothing was built or changed online. ps-checklist was read at `e4c5bfa`, with its Markdown
library as rebuilt on 2026-12-30.

**The library is the best source for problems already in the catalog.** It is generated,
ignored by Git and not published, but lies on the shared image, so both hosts can read it. It
has pages for 4,572 of the 6,253 public catalog problems. A trial reader found complete
input and output pairs on 3,672, or 80% of the pages:

| Judge link | Problems | Pairs found | No page | Page, no usable pairs |
| --- | --- | --- | --- | --- |
| Codeforces, nearly all gyms | 2,762 | 2,177 | 443 | 142 |
| QOJ, no Codeforces or AtCoder link | 2,722 | 1,391 | 652 | 679 |
| oj.uz | 553 | 96 | 379 | 78 |
| AtCoder | 189 | 8 | 180 | 1 |

The remaining 27 problems have no page. Only a few pairs were looked at by eye.

**Judge pages are the source for new contests, but not for PDF statements.** 3,008 of 3,475
saved QOJ pages point to a statement document, which gives no samples. In a small random
live check:

| Judge | Pages read | With samples |
| --- | --- | --- |
| Codeforces contests | 5 | 2; the other 3 gave no HTML statement |
| Codeforces gyms | 9 | 5; 3 redirected elsewhere, 1 gave a file |
| AtCoder | 3 | 3 |
| oj.uz | 6 | 0, all PDF; 3 had a package zip |
| QOJ | 3 | 2 |

Three of the gyms were chosen because the library had their samples. Six problems had samples
in both places, and five agree. In gym 104873 G the judge reader gave `{<}{<}`, where the
library correctly has `<<`.

Proposed, not decided. This replaces "ps-checklist keeps the samples it found":

1. `psh fetch` works in a linked contest or problem folder. For each problem it reads the
   library page if there is one, otherwise asks the crawler for the judge page.
2. **No storage is added to ps-checklist.** The samples stay in the problem folder, and the
   crawler's job result is enough to carry them. The only change there is a Worker route
   that queues single Codeforces, AtCoder and oj.uz problems, as DOJ has now. No migration.
3. A sample becomes `1.in` and `1.ans`. An empty `1.in` is filled. If a sample is already
   there under any name, it is skipped. Otherwise it takes the next free number. Files with
   content are never replaced.
4. Unclear or interactive samples are not written; `psh` names the problem and its link.
5. `psh new LINK` runs it at the end. A failure there leaves the folders and links as they are.
6. The library's place is a setting in `config.toml`. Without it only judge pages are used.
7. Next stage: packages from oj.uz, which are public files that `psh` can download itself.
   QOJ attachments need the crawler's login and stay out.

## 2026-12-30 — Tried on a real contest

The user asked to test the existing commands on their practice of 2026-12-29, Codeforces 2301,
in `/srv/workspace/ps/20261229`. Everything ran on a copy; the real folder is unchanged.

- `psh run`: A to G ran, and each output matches the official sample answer. H and I hold the
  unchanged template, so they give only the compiler's `MAXN` error.
- `psh link` and `psh push`: with the live crawler through guest access, all nine folders got
  the right problem, the practice date was 2026-12-29, and A to G would be saved while H and I
  are skipped. The import, practice and save calls were simulated, because this computer has
  no `psh login` yet. The real import is still to be run.
- The judge reader found the one sample of each of the nine problems, so `psh fetch` would
  have filled every folder. Only the public catalog was searched for the contest.

## 2026-12-30 — The same contest with the real account

After the user signed in with `psh login`, `psh link` and `psh push` were run in the real folder,
now without simulation. The account already had the contest and its practice record of
2026-12-29, so nothing was imported. All nine folders were linked, and A to G were saved as
version 1 under that record. Read back, each saved file equals the one in the folder. A second push saved
nothing new, there is still one practice record for the contest, and the only change in the folder is the
new `psh.toml`. Importing a missing contest from `psh` is still untested with a real account.

## 2026-12-30 — The API for `psh fetch` (plan)

The user wants the API built first. From the source of ps-checklist at `e4c5bfa`: the crawler
reads single problems of every judge and accepts them from the queue, and the queue function
allows `cf`, `atcoder` and `ojuz`. Only the Worker refuses them, so the crawler and the
database need no change.

One new route, in `deploy/worker/src/index.js`:

    POST /api/enqueue/fetch/{cf,atcoder,ojuz}/problem   {"url": "<problem link>"}

- The reply is the same job as for a contest, and `/api/job/result?id=` gives the problem.
  `psh` uses its `samples`, `taskMode` and `materials`.
- Only canonical problem links of that judge are accepted. The Worker builds the link that is
  fetched, so no other address can be requested.
- Signed-in users only, with a limit of its own (120 an hour), so it cannot use up the
  limit for contest imports.
- The queue runs one job per judge at a time and holds 20 per user. Asking again within five
  minutes returns the same job.
- oj.uz is included for its package link, which the grader stage needs. QOJ is left out: it is
  read with the user's own QOJ login, and most of its statements are PDF.

Steps: (1) route and Worker tests, with each built request also read by the real crawler code;
(2) deploy the Worker and check one problem of each judge, after the user's approval;
(3) `psh fetch`; (4) try it on Codeforces 2301. There the inputs exist without answers, so
`psh fetch` must add a missing `1.ans` beside an input that equals the sample.

Considered and not proposed: storing samples online by problem ID. It would work without the
shared disk, but needs a table, an upload from the library after each rebuild, and rules for
keeping statement text private.

## 2026-12-30 — Samples stored in ps-checklist (plan, replaces the two before)

Decided by the user: ps-checklist will store samples for its problems. For problems that have
none stored, such as those of contests added from Codeforces, AtCoder or DOJ, `psh` still asks
only ps-checklist, which reads the judge. This replaces "no storage", reading the library from
`psh`, and the route that takes judge links.

Checked for this model:

- A contest added from those three judges gets permanent problem IDs, so one API by problem
  ID covers both cases. The APIs that add contests are already online.
- Samples on judge pages: Codeforces and AtCoder are read already, unless the statement is a
  PDF. **DOJ is not read:** its own problem 862 shows samples in `.sample-pair` blocks, which
  the reader ignores. Seven random DOJ problems of the catalog were all PDF.
- DOJ lists the problems of a contest only after it ends, so nothing works during one.

Proposed:

1. **Table** `catalog.problem_samples`: problem ID, samples as `{kind, input, output}`, where
   they came from, and when. Order of trust: corrected by hand, library, judge page. A less
   trusted source never replaces a more trusted one.
2. **`POST /api/problem/samples`** `{problemIds}`: stored samples of up to 100 problems.
3. **`POST /api/problem/samples/fetch`** `{problemId, jobId?}`: stored samples if there are
   any. Otherwise it queues the judge page, by the problem's own link in the catalog in the
   order Codeforces, AtCoder, DOJ, and returns a job. Called again with the finished job, it
   checks that the job is for that link, stores the samples and returns them. The caller
   never sends a link or samples, so one user cannot put wrong samples in front of others.
4. **Upload** from the Markdown library by a script on this computer, with a dry run first,
   repeated after a rebuild. It is not a public API.
5. **DOJ samples** in the crawler's reader. The crawler's computer then needs the new code.

Both routes need a signed-in user. A page without samples stores nothing, so it can be tried
again. QOJ and oj.uz pages are not read on request: they come through the upload.

Order: migration, API, DOJ reader and upload script with tests on the local copy; then, with
the user's approval, backup, migration, Worker, crawler, upload; then `psh fetch`.

Not settled: whether the library is the source the user means for storing, and its format.

## 2026-12-30 — Sample storage and API built (not released)

The user approved the plan. Built in ps-checklist, uncommitted on `e4c5bfa`: the migration
`20261230000000_problem_samples.sql`, both routes in the Worker, DOJ samples in the crawler, and
`scripts/upload_samples.py`. Its guides describe the result.

- The library reader now finds samples on 3,888 of 4,572 pages, 6,789 samples in total. New since
  the trial: old USACO text blocks, tables, and other labels. Interactive problems are left out.
- Of 108 random pages, 59 could be compared with their live judge page. 57 were equal; in the
  other two the judge reader had missed an output that the library has.
- A rehearsal ran the real Worker and crawler code here against the local database: two
  Codeforces problems, one from AtCoder and DOJ 862 were read, stored and returned in 1 to 2 seconds
  each. A DOJ problem with a PDF and one with only a QOJ link gave their errors.
- 321 Python tests and the Node tests pass. The local database has the migration and samples.

Limits: nothing is online. DOJ samples need the new crawler code on the old computer. There is no
page to correct samples by hand, only the source name for it. The local preview server does not have
the two routes, since `psh` cannot sign in to it.

### Later the same day: which checklist problems have samples

The user asked whether the samples of the checklist problems are ready, since they come from the
Markdown library they are still collecting. The library was rebuilt meanwhile, and the reader learned
HTML, indented code and newer USACO text. This replaces the count of 3,888: samples are now read
from **4,297** of 4,572 pages, for the 6,253 problems of the public catalog. Of 54 more random pages,
mostly ones the first version could not read, 36 could be compared with their judge page, and all
were equal. The rest of the catalog has no library page, no statement yet, an interactive problem, or
an unclear page. The upload is repeated as the library grows; it is still only in the local database.

## 2026-12-30 — Graders and problem types (investigation and plan)

The user asked whether graders are ready, and proposed storing the kind of each problem, so that
`psh run` can decide by itself how to run it. Nothing for this is stored yet: the library has ten
zip attachments, and neither the catalog nor the samples table records a type.

Sources, read-only checks:

- **oj.uz**, linked from 643 checklist problems: each page gives a type. In 24 random problems, 13
  had a package, 6 of them with a C++ grader, and most others with sample files in clear form. That
  suggests about 160 graders, but the sample is small. A type of `Batch` does not say that there is
  a grader; the package does.
- **BOJ**, linked from 4,532: the page of a contest labels each problem, including special judge
  (`스페셜 저지`). The existing reader returned labels for all 5 contests tried. 906 contests have
  such a page. Only 12 problems have labels stored now.
- **Library text** can add types for others, such as interactive ones, and an allowed error such
  as `10^{-6}`. It is less reliable than a label.

Proposed, before the release, since the API is not used yet:

1. Two more tables beside the samples, each row with its source and the same order of trust:
   - type: `batch`, `grader`, `interactive`, `communication` or `output_only`; whether a special
     judge checks it; the allowed error; time and memory limits;
   - grader files as name and text, like saved solutions, readable only when signed in.
2. One API returns samples, type and grader together: `/problem/testing` instead of
   `/problem/samples`.
3. A script reads the 906 BOJ contest pages and 643 oj.uz problems slowly, once, and uploads
   types, graders and the samples in packages. New problems get theirs with the judge page.
4. `psh fetch` writes the type in `psh.toml`, where the user can change it, and the grader files.

| Type | `psh run` |
| --- | --- |
| batch | As now |
| special judge | A different answer is shown as `DIFFERENT`, not `WRONG`; a known allowed error is used |
| grader | Compiles with the grader; says so if it is missing |
| interactive | Runs in the terminal, unless there is a grader |
| communication | Compiles both files with the grader; otherwise says it cannot run it |
| output only | Runs without comparing |
| unknown | As now |

## 2026-12-30 — Types, graders and psh fetch (build)

The user approved the plan above. Built on this computer only: nothing is online or committed.

ps-checklist:

- One table, `catalog.problem_testing`, replaces the unreleased samples table and the two more
  that were planned. A row is one part of a problem: `samples`, `type` or `grader`. Sources are
  `manual`, `collected` and `judge`, in that order of trust.
- The API is `/problem/testing` and `/problem/testing/fetch`. An interactive problem now returns
  its type, not an error.
- `catalog/collect_testing.py` saves BOJ labels and oj.uz pages with packages, and
  `scripts/upload_testing.py` combines them with the library. It replaces `upload_samples.py`.
- **Fixed while building:** the database keeps BOJ links in another table than the other links,
  so at first no label matched. The BOJ contest reader refused links that lead to a page with
  several contests, so the collector reads every table of the page instead.

ps-helper: `psh fetch`, which `psh new LINK` also runs; the problem's type in `psh.toml`, followed
by `psh run`; a clear message for an untouched template; and no blank line after each test in the
packaged template. An example solution from a grader package carries the same mark as `.out`
files, so `psh push` skips it until it is changed.

Statements against BOJ labels, with 512 labelled problems collected so far: all 24 statements that
say any answer is accepted are special judge, and so are all 15 with an allowed error. Another 25
special judges are not visible in the statement. So a missing label is stored as unknown, not as
"no special judge".

Checks on native Ubuntu: 134 psh tests, 329 Python tests and the Worker tests of ps-checklist
pass. Not yet done: the full collection, which is running, and `psh fetch` against a real server.

## 2026-12-30 — Names, other judges and the local trial

The user asked for good names of graders and samples, said that problems with only a PDF need no
support, and asked to support other judges of the checklist that share a format.

**Collected:** all 1,459 pages, without a failure in the end. For the 6,253 checklist problems the
local database now has 5,817 types, 4,491 with samples and 173 with a grader or library. 990 or
more are marked special judge.

**Names.** oj.uz packages call the grader `grader`, `stub`, `sample_grader` or `tregrader`, and
samples `sample-01-in.txt`, `grader.in.1`, `01` with `01.a`, or `in/` with `out/`. Files are now
recognized by content: `grader.cpp` always, example solutions without `_sample`, and libraries named
after their header. `psh fetch` writes `solution` in `psh.toml` instead of leaving it to a guess.
Every grader is compiled with its example solution. Seven have none:

| Problem | Why |
| --- | --- |
| JOI18_airline, IOI12_scrivener | The official files do not compile |
| JOI15_memory | Two graders, simple and strict |
| CEOI08_snake | The header of the library is missing |
| BOI18_worm, IOI10_maze, JOI21_aerobatics | No grader for a solution, only a helper, viewer or header |

**Judges**, in samples of live pages of problems without library samples:

| Judge | Pages with samples | Decision |
| --- | --- | --- |
| Codeforces contests, AtCoder | Most | Used |
| QOJ | 17 of 40, about 700 of 1,662 problems | Added |
| oj.uz | 4 of 40; the rest are PDFs, and packages are collected already | Added |
| DOJ | 0 of 13 in the catalog, but all 7 of a recent contest | Used |
| Codeforces gym | 4 of 22, but all of a 2026 gym | Used last |
| BOJ | Not measured | Left out: its terms limit copies, and ps-checklist already stores only its links and labels |

The API tries the next judge when a page has no samples.

**Fixed in the ps-checklist crawler:** it crashed on some QOJ pages, dropped a QOJ sample output when
a heading such as Note was repeated, and did not know two more formats of QOJ and oj.uz. Compared
with the library, 16 of 18 QOJ problems were equal before the fix, and the other two were this bug.

**Local trial** with the real Worker and crawler code, the local database and a temporary account:
`psh new LINK` for APIO 2022, JOISC 2022 Day 3, AGC 058, Hello 2020, KOI 2024, JOI Open 2013, BOI 2000
Day 2, gym 106849 and a DOJ contest gave samples, types and graders, or the reason and a link for
PDFs. Each took 1 to 42 seconds. Codeforces 2050, which ps-checklist did not have, was imported: the
first import with a signed-in account. Runs with one and two solution files and a grader, and a push,
worked. The account and its settings were removed; contest 2050 stays in the local database.

Checks on native Ubuntu: 136 psh tests, 334 Python tests and all Node tests of ps-checklist pass.
Not done: anything online, and WSL. The online crawler on the old computer needs the new code for the
QOJ, oj.uz and DOJ readers.

## 2026-12-30 — psh fetch on a real practice folder

At the user's request, `psh fetch` and `psh run` ran in the real folder of Codeforces 2301, still
against the local copy of ps-checklist. In 25 seconds all nine problems got their sample answer and
limits. A to G are `OK`; H and I are the untouched template. The only changes were a new `1.ans` and
`psh.toml` in each folder, and the empty `1.in` of H and I filled.

**Fixed:** removing a line from the packaged template made older untouched folders look written, so
`psh push` would have uploaded them. The earlier template is now recognized too. 137 tests pass.

## 2026-12-30 — The template keeps its blank line

This replaces the template change in the two sections above. The user wants `cout << endl;` after
each test in the template: it flushes the output and separates the test cases. The line is back,
and the code that recognized two templates is removed. The checker ignores blank lines anyway.
136 tests pass.

## 2026-12-30 — Problem details in psh.toml, and the online release

The user asked why `psh.toml` had so little. `psh fetch` now writes the title, link, type (also
`batch`), special judge (also `false`), allowed error and limits: a missing line means unknown.
With its own link, a folder can be renamed. Linking a folder to another contest or problem removes
these lines for the old one. On the 2301 folder only `psh.toml` files changed.

Released with the user's approval:

1. Backup `20261230T073542Z`: 67,415 rows in 69 tables, and its list of contents can be read.
2. Migration `20261230000000`, then 5,817 types, 4,491 samples and 173 graders. Only signed-in users
   can read them, and only the server can write.
3. The API, version `09fbd691`. Without a sign-in it answers 401.
4. `psh fetch` with the user's account on the 2301 folder: 81 seconds while the crawler read nine
   pages, then 9 seconds. The files did not change.
5. ps-checklist `beta` at `b795dfa`. The user's own 12 unpushed commits of statements stayed local.

**Fixed during the release:** the upload script sent each row by itself, which took over 10 minutes
online and now takes 16 seconds; and it chose at random between two BOJ labels of one problem, so
the first upload had 5 types to correct.

Checks: 141 psh tests, 334 Python tests and all Node tests of ps-checklist pass on native Ubuntu.
Not done: WSL, and the new QOJ, oj.uz and DOJ readers online, which need `git pull` and a restart of
the crawler on the old computer.

## 2026-12-30 — No limits per problem

This replaces the time and memory limits in the sections above. The user decided that limits are
only for running locally. `time` and `memory` in `~/.config/psh/config.toml` are now the defaults,
10 seconds and 1024 MB without them, and `-t` and `-m` set them for one run. `psh fetch` does not
write them, `psh run` ignores them in `psh.toml`, and the note about a run over the limit is gone.
The lines were removed from the nine files of the 2301 folder.

In ps-checklist, the API and the upload script no longer store them, and migration
`20261230010000` removes them. It must follow the API. It ran on the local database only.

Checks: 141 psh tests, 334 Python tests and the Worker tests pass on native Ubuntu. Online still has
the limits until the next release; `psh` ignores them.

Released the same day with the user's approval: backup `20261230T082306Z`, API version `0578253f`,
then the migration. Online has 5,816 types and no limits, and samples and graders are unchanged.
`psh fetch` with the user's account still works.

## 2026-12-30 — Stopped here

The user stopped work on `psh` for now: the commands that matter most and need no AI exist. `psh
help` and `psh config` were added last. What remains is in the summary.

[Topic records](README.md)
