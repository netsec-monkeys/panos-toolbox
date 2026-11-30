# Shared memory

The repository is the only memory both maintainers share. It is **public**.

## Where each fact goes

| Fact | File | Written |
|---|---|---|
| State of `develop`: tools, next steps, open points | `claude/STATUS.md` | last commit of a pull request |
| Progress of a running task | `claude/work/<branch-short-name>.md` | at every checkpoint |
| Design decision, console | `docs/console/decisions.md` (ADR) and `roadmap.md` | with the code |
| Design decision, other areas | the matching file in `docs/<area>/` | with the code |
| Stable rule or gotcha every session needs | `CLAUDE.md` | with the change that causes it |
| Personal preference, local path, own lab | `CLAUDE.local.md` (git-ignored) | any time |

Claude Code auto memory and claude.ai memory are private conveniences. If the other side
would need a fact, write it in the repository.

## Reading

At the start read only `claude/STATUS.md`. Open other documents only when the task needs
them. When memory and code disagree, the code wins: fix the memory in the same pull request.

## Work note (one per branch, so notes never conflict)

Create it from `claude/work/TEMPLATE.md`. Update it, commit and push:

- after each completed step;
- before ending a session, or when usage limits are close;
- whenever something would be lost if the session stopped now.

## Closing a task (before the pull request is marked ready)

1. Merge the latest `origin/develop`.
2. Move durable decisions and gotchas to the files in the table.
3. Update only the lines of `claude/STATUS.md` that your task changed. Keep it within one
   page; rewrite or delete stale lines instead of appending a history (git has the history).
4. Delete your work note. Commit and push.

A small change (one or two files, clear requirement) needs no work note: the draft pull
request description is enough. Update `STATUS.md` only if one of its lines became false.

## Never write

Passwords, API keys, tokens; customer or company names; real hostnames, IP addresses, serials
or user names; data copied from Tech Support Files, log bundles or captures; local paths;
private information about people.
