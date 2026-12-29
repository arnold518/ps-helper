# Using psh

`psh` sets up contest folders and runs solutions against their inputs. It
needs Python 3.11 or newer, `uv` and `g++`. Only `login`, `link`, `push`
and `new` with a link use the network.

## Install

From the project folder:

```bash
uv venv --python 3.13 ~/.venvs/ps-helper
VIRTUAL_ENV=~/.venvs/ps-helper uv pip install -e .
ln -s ~/.venvs/ps-helper/bin/psh ~/.local/bin/psh
```

Optional settings, in `~/.config/psh/`:

- `config.toml` with `practice = "~/path/to/practice"`: where `psh new` makes
  contest folders. Without it, they go in the current folder.
- `template.cpp`: the starting `main.cpp`. A `template.cpp` inside a contest
  folder is used first. Without either, the packaged one is used.

## Start a contest

```bash
psh new 13           # today's folder with AA to MM
psh new A B C1 C2    # AA BB C1 C2
psh new 8 -n mock-3  # another folder name
psh new https://codeforces.com/gym/105789   # its problems, already linked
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

Linking to another contest keeps the old practice record. Delete it on the site if it was
a mistake.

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

Without an answer file the output is only shown. Answers are compared word by word,
ignoring spacing; `-e` also accepts numbers with a small absolute or relative error. For a
problem with several valid answers, `WRONG` only means different.

**What it compiles.** `solution` in `psh.toml` if set, otherwise the files that match a
header (`fish.h` for `fish.cpp`), otherwise `main.cpp`, otherwise the only `.cpp` file. If
none of them has a `main()`, `grader.cpp` is added.

**Fixed file names.** If the source opens files by name, such as `horses.in` and
`horses.out`, each input runs in a temporary folder under that name, and the written file is
what is compared. Only names written directly in `freopen`, `fopen`, `ifstream` or
`ofstream` are found.

**After a crash** by a signal, that input runs again with the `-g` checks, to show the error
and the line in your code. `psh run -g` shows the full report.

- Flags are `-O2 -std=gnu++20 -Wfatal-errors`. The first run prepares
  `bits/stdc++.h` for them in `~/.cache/psh`, which takes a few seconds.
- The limits stop a program after 10 seconds, 1 GB or 64 MB of output. The stack may use
  all of the memory. With `-g` the program may use twice the memory. Times are for this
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
one. Folder `AA` is problem A and `C1` is C1. A `psh.toml` in a problem folder is
for the exceptions:

```toml
problem = "https://qoj.ac/problem/8674"    # no contest, or another folder name
solution = ["Alice.cpp", "Bob.cpp"]        # which files to save
```

Without `solution`, it saves the files that match a header (`fish.h` for
`fish.cpp`), otherwise `main.cpp`, otherwise the only `.cpp` file. Graders, inputs
and outputs are never sent, and an unchanged template is skipped. Changed code
becomes a new version. If the contest folder has a date, the version is attached
to that contest's practice record within a day of it.

The exit code is 0 when nothing failed, 1 when a folder could not be saved and 2
when `psh push` could not work at all.

[Guides index](README.md)
