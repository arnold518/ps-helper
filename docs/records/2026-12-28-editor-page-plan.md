# Editor page plan

Started: 2026-12-28. Status: open. Code state: `main` at `43c52ac`, no code.

## Summary

Plan, not yet accepted, for part 2 of 3: a simple online C++ IDE with a
terminal that has [psh](2026-12-28-psh-plan.md), running code on the user's
machine. Proposed: the machine serves the page itself over the private
network, and ps-checklist links to it. Next: the user's answer on that.

## 2026-12-28 — Plan

### What the page has

- **Left**: the statement from the offline library when it has one, otherwise
  a link to the judge.
- **Right**: a C++ editor with tabs for `main.cpp`, and `gen.cpp` and
  `brute.cpp` when they exist. It autosaves. Autocomplete is off by default.
- **Bottom**: *Tests* (samples, own inputs, differences, time, compile errors)
  and *Terminal*.
- **Top**: contest folder, `AA` `BB` `CC`, **Run**, **Run with checks**
  (sanitizers), **Save**.

Left out: a general file tree, extensions, settings pages, a debugger.
CodeMirror for the editor and xterm.js for the terminal.

### How it works

`psh serve` runs on the machine as a service. It serves the page, reads and
writes the practice folder, and is the only thing that runs solutions.

- **Files** on disk are the only copy. Saving sends the version it started
  from, so an edit made elsewhere is reported instead of overwritten.
- **Run** uses the same code as `psh run` in the terminal.
- **Attempts**: when a training attempt is active for this problem, the
  service adds first compile, first sample pass and saved code to it. Without
  one, the page works the same.

### Why the machine serves the page

A page on the public ps-checklist site could also connect to the machine. Then
anyone able to change that site's scripts could type into the terminal.
Serving the page from the machine avoids this, and the public site needs only
a link. The cost is that the page does not open while the machine is off.

### Safety

- The service listens on the machine only and is reached through Tailscale.
  It also checks who is connecting and refuses requests from other sites.
- Solutions run in `bwrap` with no network, a time limit, a memory limit
  (2 GB by default), an output limit, and one run at a time.
- The terminal runs in its own `bwrap` that sees the practice folder and
  system programs, with no network and no credentials. `psh` inside it asks the
  service to run code and to contact ps-checklist.

### Measured on the native Ubuntu host

| Check | Result |
| --- | --- |
| `bwrap` without root | Works; network blocked inside |
| `bwrap` started inside `bwrap` | Refused, so the terminal cannot sandbox solutions itself |
| 600 MB program under a 256 MB address-space limit | Stopped |
| Compile one 3 KB solution, `-O2 -std=gnu++20` | 3.3 and 4.0 s |
| Same, with a precompiled header for those flags | 1.1 s |

The machine has 7.3 GB of memory, with 2.2 GB available at the time.

### Done when

- Edit, run and see sample differences from another computer on Tailscale.
- An endless loop, a memory leak and endless output are each stopped, and the
  page still responds.
- The terminal cannot read files outside the practice folder.
- Closing the browser and returning keeps the files and the terminal session.

### To check while building

- Tailscale's HTTPS address and identity information, which were not tried.
- Memory limits for sanitizer builds. They reserve a very large address space,
  so they need a control-group limit; `systemd-run --user` failed in the shell
  used here because its session variables were missing.
- Whether `bwrap` works the same on WSL.

[Topic records](README.md)
