# Using psh

`psh` sets up contest folders and runs solutions against their inputs. It
needs Python 3.11 or newer, `uv` and `g++`. Only `login` and `push` use the network.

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

## Run a solution

```bash
psh run              # compile main.cpp, run every input
psh run 2.in         # only this input
psh run -g           # find bad memory access, overflow and bad indexes
psh run -i           # type the input yourself
psh run a.cpp grader.cpp
psh run -t 2 -m 256 -e 1e-6
```

With no input files, it reads from the terminal.

| Input | Expected answer |
| --- | --- |
| `1.in` | `1.ans`, otherwise `1.out` |
| `in`, `in2` | `ans`, `ans2` |
| `input.01.txt` | `output.01.txt` |

Files named `out` or `out2` are treated as the program's own old output, not
as answers. Without an answer file the output is only printed. Answers are
compared word by word, ignoring spacing; `-e` also accepts numbers with a small
absolute or relative error. For a problem with several valid answers, `WRONG`
only means different.

- Flags are `-O2 -std=gnu++20 -Wall -Wfatal-errors`. The first run prepares
  `bits/stdc++.h` for them in `~/.cache/psh`, which takes a few seconds.
- The limits stop a program after 10 seconds, 2 GB or 64 MB of output.
  Times are for this machine. Memory below 32 MB is not measured.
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

`psh push` needs to know the contest. Write its link in `psh.toml` in the contest
folder; the contest must already be in your ps-checklist:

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
