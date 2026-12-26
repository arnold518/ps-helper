# Changelog

Meaningful completed changes, newest first. Each entry says what changed and
why, the checks run, and their limits. Current state is in the
[status](STATUS.md).

## 2026-12-26

### Repository and recording system

- Added `AGENTS.md` (with `CLAUDE.md` importing it), `README.md`, `.gitignore`
  and the `docs/` tree, at the user's request to set the repository up like
  `connecting-the-dots` and `lifelog`. The recording rules and most
  index pages are theirs, unchanged. The plans and assets indexes are emptied,
  and the project rules in `AGENTS.md` are new.
- Left out on purpose: a project description, because the user has not stated
  the scope yet; code, a language or project file, and a license.
- Checks: relative links in all Markdown files resolve; no whitespace errors
  (`git diff --check`). There is nothing to build or test.
