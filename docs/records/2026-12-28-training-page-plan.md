# Training page plan

Started: 2026-12-28. Status: open. Code state: `main` at `43c52ac`, no code.

## Summary

Plan, not yet accepted, for part 1 of 3: a page in ps-checklist that times the
three phases of solving one problem and collects evidence for each. It also
defines the attempt, the shared record that the
[editor page](2026-12-28-editor-page-plan.md) and
[psh](2026-12-28-psh-plan.md) write to. Next: agree on the attempt.

## 2026-12-28 — Plan

### What the user does

1. On a problem in ps-checklist, press **Start training**.
2. **Idea**, on paper. Take a photo or record an explanation, from the
   computer or by opening the same page on a phone.
3. **Implementation plan**, on paper. Before moving on, tick a short check:
   a sample traced by hand, bounds, overflow, resets between tests, complexity.
4. **Code**. Press **Open editor**. The timer keeps running on this page.
5. **Finish**. Confirm the first submission's result, give a cause for each
   failed one (wrong idea, missed case, implementation slip, too slow), and
   write one line on what to do differently.

The page shows one problem, one phase and one timer, without the sidebar.
Pause and going back a phase are allowed and recorded. Every evidence item is
optional. Past attempts appear on the existing problem panel.

### The attempt

An attempt is one try at one problem by one user. Repeats are new attempts.

- **Attempt**: problem URL (required), catalog problem when there is one,
  practice record when it was part of a contest, mode (`training` or `free`),
  result, public or private (private by default).
- **Events**: append-only rows with an ID made by the sender, a time and a
  type: phase started, paused, first compile, first sample pass, code saved,
  submission failed with its cause, AI help used with its level, finished.
- **Files**: photo, audio or source code, each with a phase.

Phase times are computed from events, not stored. A phone, a computer and
`psh` can therefore write at the same time, and `psh` can send events late
after working offline without creating duplicates. One attempt per user is
active at a time.

### Changes in ps-checklist

- **Database**: `user_data.practice_attempts` exists and is empty, but
  `session_id` is required. Make it optional and add the problem URL. Add
  tables for events and files, with the same owner-only policies.
- **Repeat contests**: `one_practice_per_contest` prevents a second record for
  the same contest. Remove it, and the matching check in the app and form.
- **API**: create, finish and list attempts, read the active one, add events,
  add and read files. The hosted Worker and the local server each need them,
  as with existing routes.
- **Files**: a private R2 bucket, like the existing notes bucket. Photos are
  resized in the browser, which also removes location data. Limit 25 MB each.
- **Access for `psh`**: a token created on the Account page, stored hashed,
  valid only for attempts and practice records, and revocable.
- **Limits at first**: the page is shown only to admin accounts.

### Result

Submission sync already covers Codeforces, AtCoder, BOJ and DOJ, so the page
can suggest the first submission made after the attempt started. It runs about
hourly. QOJ and oj.uz submissions are not synced and are entered by hand.

### Done when

- Reloading, or switching from computer to phone, keeps the phase and time.
- A photo and a recording made on a phone appear on the computer.
- Sending the same event twice stores it once.
- Another account cannot read the attempt or its files.
- The same contest can be recorded on two dates.

### To check while building

Recording formats differ between phone browsers. The local server's content
policy allows only its own and `data:` images, so previews may need a change.

[Topic records](README.md)
