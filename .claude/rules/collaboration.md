# Collaboration: two maintainers, independent Claude sessions

Maintainers: Alberto Bernardi and Manuel Vettorello, with equal standing. Each one works with
their own Claude sessions. Sessions cannot see each other, and private memory (claude.ai
projects, account memory, Claude Code auto memory, `CLAUDE.local.md`) is never shared.
**Only what is pushed to this repository is known to the other side.**

"The user" below means the maintainer you are working for in this session.
Memory rules are in `memory.md` (same folder).

## Start of every task

1. `git fetch --prune origin`. Never rely on a local `develop` that was not just updated.
2. Read `claude/STATUS.md`.
3. List open pull requests, drafts included
   (`gh api repos/netsec-monkeys/panos-toolbox/pulls`), and read the "Areas touched" of each.
4. If your task overlaps an open pull request (same files or same behaviour), stop and tell
   the user which one. Do not start until the user decides.
5. Resuming a task: switch to its branch, pull, read its `claude/work/` note.

## Branches and claiming work

- One task, one branch, one maintainer: `feature/<github-login>/<short-name>`, from an
  up-to-date `origin/develop`. Keep branches short-lived.
- Claim the task before writing code: commit the work note, push the branch, open a **draft**
  pull request into `develop`. This is the lock the other side can see.
- Never commit to, push to, or rewrite the other maintainer's branch unless the user says the
  other maintainer asked for it.
- One session per working tree. Parallel sessions on one machine use separate git worktrees.

## Shared files (conflict hot spots)

`CLAUDE.md`, `.claude/`, `.github/`, `pyproject.toml`, `README.md`,
`src/panos_toolbox/cli.py`, `src/panos_toolbox/common/`.

- Touch them only when the task needs it, with minimal hunks; list them in the pull request.
- A change to the interface of `common/` goes in its own small pull request, merged first.
- Changes to the working rules (`CLAUDE.md`, `.claude/`, `.github/`) go in their own pull
  request and need the other maintainer's approval.
- Sequential identifiers (`ADR-NNNN`): take the number after merging the latest `develop`.
  On a collision, the pull request merged later renumbers.

## Integration

- No direct commits or pushes to `develop` or `main`: pull requests only.
- Before asking for review: `git merge origin/develop` into the branch, resolve conflicts,
  run the tests, then fold the work note into `claude/STATUS.md` (see `memory.md`).
- Do not rebase or force-push a branch once its pull request is open.
- Resolving a conflict: keep the intent of both sides. If they cannot both be kept, ask the
  user; never drop the other maintainer's change silently.
- Review is done by the other maintainer. Merge with a merge commit, only after approval,
  green tests and the user's go-ahead. If `develop` moved in between, update and test again.
- Release: pull request `develop` -> `main`, merged **only on Alberto's explicit say**.

GitHub rulesets (`protect-develop`, `protect-main`) require a pull request, one approval of
the latest push, resolved conversations, merge commits and green checks, with no bypass. Never
try to work around them: if a merge is blocked, tell the user what is missing.

## Temporary exception: single maintainer

Until the second maintainer has joined the repository, the rulesets require no approval.
Pull requests, green checks, resolved conversations and merge commits stay mandatory.
A maintainer may merge their own pull request, only on their explicit go-ahead.
`develop` -> `main` still needs Alberto's explicit say.
This overrides the review and approval rules in this file and in `CONTRIBUTING.md`.
When the second maintainer joins: restore the approval settings of both rulesets (one
approval, approval of the latest push, extra approval for unattributed changes) and remove
this section.

## What needs no confirmation

Commits and pushes on the user's own feature branch, and opening or updating its draft pull
request. Everything else that changes the remote (marking ready, merging, deleting branches,
repository settings) needs the user's explicit say.
