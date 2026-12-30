# Using psh

`psh` sets up contest folders and runs solutions against their inputs. It
needs Python 3.11 or newer, `uv` and `g++`. Only `login`, `link`, `fetch`, `push`
and `new` with a link use the network.

## Install

From the project folder:

```bash
uv venv --python 3.13 ~/.venvs/ps-helper
VIRTUAL_ENV=~/.venvs/ps-helper uv pip install -e .
ln -s ~/.venvs/ps-helper/bin/psh ~/.local/bin/psh
```

`psh` alone shows what it can do, and `psh help run` every option of a command.

## Settings

```bash
psh config                       # show them, with the template and account in use
psh config practice ~/practice   # where psh new makes contest folders
psh config time 5                # limits of psh run, in seconds and MB
psh config memory 512
psh config time default          # back to the usual value
```

Without them, contest folders go in the current folder, and the limits are 10 seconds and
1024 MB. They are saved in `~/.config/psh/config.toml`, separately on each computer.

A `template.cpp` in `~/.config/psh/` is the starting `main.cpp`. One inside a contest folder is
used first. Without either, the packaged one is used.

## Start a contest

```bash
psh new 13           # today's folder with AA to MM
psh new A B C1 C2    # AA BB C1 C2
psh new 8 -n mock-3  # another folder name
psh new https://codeforces.com/gym/105789   # its problems, linked, with samples
```

Each problem folder gets `main.cpp` and an empty `1.in`. `psh new` always starts
a new contest: a second one on the same day is `YYYYMMDD-2`, and a name that
exists is refused. The folder goes in the configured practice folder, otherwise
beside the dated contest you are in, otherwise in the current folder.

To add problems to the contest you are in, from its folder or a problem folder:

```bash
psh add D            # DD
psh add D E F1       # DD EE F1
```

A problem folder that already contains anything is left unchanged.

## Link folders to ps-checklist

This needs `psh login`, described below. `psh link` tells `psh` which contest or problem
a folder is.

```bash
psh link https://codeforces.com/gym/105789   # this contest
psh link latin america 2025                  # search contest titles
psh link                                     # your practice records of this day
```

It shows which problem each folder is and asks before linking. Then it creates the
practice record with the folder's date, unless there is one within a day, and writes
`psh.toml`. It never changes your code or creates folders.

A problem link, used inside a problem folder, links only that problem and creates no
practice record. A contest link used there is for the contest folder above.

| Folder | Counts as |
| --- | --- |
| Name starts with a date, or `psh.toml` has `contest` | Contest |
| Inside one of those, or has its own `main.cpp` | Problem |
| Subfolders with `main.cpp` | Contest |
| Any other folder with a `.cpp` file | Problem |

A missing Codeforces, gym, AtCoder or DOJ contest is imported into ps-checklist. Only whole
contests can be imported, so a missing Codeforces or AtCoder problem brings its contest. If
an existing contest shares many problem titles, `psh` first asks whether it is the same
one. Say yes to avoid a duplicate. An import stays even if you then decide not to link.

If the import has to wait, because the crawler is offline or the problems are not
published, the link is saved. Run `psh link` again later. `psh new` with a link then makes
`AA` to `MM`. Contests of other judges must be added on the site.

Linking a folder to another contest or problem removes the title, link and type of the
old one from the problem folders. Run `psh fetch` again. The old practice record stays; delete
it on the site if it was a mistake.

## Get samples, graders and problem types

`psh fetch` needs a linked folder. In the contest folder it handles every problem, and in a
problem folder only that one. `psh new` with a link runs it for you.

- **Samples** become `1.in` and `1.ans`, and so on. A sample that is already there under any
  input name is not written again; only its missing answer is.
- **About the problem:** its title, link and type go in its `psh.toml`, described below.
  A line that is missing is not known. A line that is there already stays, so your corrections do
  too.
- **A grader** is always `grader.cpp`, whatever its package called it. Headers keep their names.
  Its example solution, such as `fish.cpp`, is written only if you have not started. Write your
  solution in that file; `psh push` skips it until you change it. A problem with two programs has
  two such files. `solution` in `psh.toml` names them.
- **A library** of an old problem, such as `libmean.c`, is for your own `main.cpp`.

No file with anything in it is ever changed. The data comes from ps-checklist. If it has no
samples, it reads the problem's judge pages, which needs the crawler to be online: Codeforces,
AtCoder, QOJ, oj.uz and DOJ, but not BOJ. PDF statements are not read. Otherwise `psh` shows the reason and a link. The exit code is 1 if any problem has
nothing to test with.

## Run a solution

```bash
psh run              # compile the solution, run every input
psh run 2.in         # only this input
psh run fish.cpp     # another solution
psh run -g           # find bad memory access, overflow and bad indexes
psh run -i           # type the input yourself
psh run -t 2 -m 256 -e 1e-6
```

With no input files, it reads from the terminal.

| Input | Expected answer | Your program's latest output |
| --- | --- | --- |
| `1.in` | `1.ans` | `1.out` |
| `in`, `in2` | `ans`, `ans2` | `out`, `out2` |

Name any other input on the command line: `psh run fish.in` uses `fish.ans`. An empty
input is skipped unless it is the only one.

**Answers are always `.ans`.** `psh` writes `.out` itself, but never replaces a file that
you wrote or changed. If a downloaded sample calls its answer `1.out`, `psh` says so;
rename it to `1.ans`.

Without an answer file the output is only shown. Answers are compared word by word, so extra
spaces and blank lines do not matter, but upper and lower case do:

- **Decimals** may differ by 1e-6, absolute or relative: `0.5` accepts `0.500000`. Use
  `-e 1e-9` for another limit. Whether you printed enough digits is not checked otherwise.
- **Whole numbers** must be equal. If the answer is `3` and you print `3.000`, `psh` says
  `WRONG`, and that `-e 1e-6` accepts it.

**The type of the problem.** `psh run` follows these lines in the problem's `psh.toml`. `psh
fetch` writes the ones it knows, and you can add or change them:

```toml
title = "Guess the Number"
problem = "https://codeforces.com/gym/105789/problem/G"
type = "interactive"   # or grader, communication, output_only, batch
special_judge = true   # several answers can be right
tolerance = 1e-9       # like -e, for this problem
```

| Line | Effect |
| --- | --- |
| `interactive` | You play the judge in the terminal, unless there is a grader or you name an input |
| `grader` | Stops with an explanation if the grader is missing |
| `communication` | Compiles both your files with the grader; without one, `psh` cannot run it |
| `output_only` | Outputs are shown and saved, not compared |
| `special_judge` | A different answer is `DIFFERENT`, not `WRONG`, and does not count as failed |

Without `special_judge`, `WRONG` may still only mean different: not every problem is labelled.

**What it compiles.** `solution` in `psh.toml` if set, otherwise the files that match a
header (`fish.h` for `fish.cpp`), otherwise `main.cpp`, otherwise the only `.cpp` file. If
none of them has a `main()`, `grader.cpp` or `stub.cpp` is added. A solution that includes
`"libmean.h"` also gets `libmean.c` or `libmean.cpp`.

**Fixed file names.** If the source opens files by name, such as `horses.in` and
`horses.out`, each input runs in a temporary folder under that name, and the written file is
what is compared. Only names written directly in `freopen`, `fopen`, `ifstream` or
`ofstream` are found.

**After a crash** by a signal, that input runs again with the `-g` checks, to show the error
and the line in your code. `psh run -g` shows the full report.

- Flags are `-O2 -std=gnu++20 -Wfatal-errors`. The first run prepares
  `bits/stdc++.h` for them in `~/.cache/psh`, which takes a few seconds.
- The limits stop a program after 10 seconds, 1 GB or 64 MB of output. Set others with
  `-t` and `-m`, or for every run with `psh config`. A problem's own limits are not used. The
  stack may use all of the memory. With `-g` the program may use twice the memory. Times are for this
  machine. Memory below 32 MB is not measured.
- Programs run with your own permissions: there is no sandbox yet.
- The exit code is 0 when nothing failed, 1 when a run failed and 2 when
  nothing could be run.

## Save solutions to ps-checklist

This needs a ps-checklist account. Saved code appears under **Show solutions** in the
problem's panel on the site.

```bash
psh login            # asks for your ps-checklist email and password
psh push             # save changed solutions
```

`psh login` keeps the session, not the password, in `~/.config/psh/session.json`,
readable only by you. `--site URL` uses another ps-checklist site.

`psh push` needs a linked folder. `psh link` writes this in `psh.toml` in the contest
folder:

```toml
contest = "https://codeforces.com/gym/105789"
```

In the contest folder it saves every problem, and in a problem folder only that
one. Without `problem` in its own `psh.toml`, folder `AA` is problem A and `C1` is C1. These
lines in a problem folder come first:

```toml
problem = "https://qoj.ac/problem/8674"    # psh fetch writes this too
solution = ["Alice.cpp", "Bob.cpp"]        # which files to save
```

Without `solution`, it saves the files that match a header (`fish.h` for
`fish.cpp`), otherwise `main.cpp`, otherwise the only `.cpp` file. Graders, inputs
and outputs are never sent, and an unchanged template or example solution is skipped. Changed code
becomes a new version. If the contest folder has a date, the version is attached
to that contest's practice record within a day of it.

The exit code is 0 when nothing failed, 1 when a folder could not be saved and 2
when `psh push` could not work at all.

[Guides index](README.md)
