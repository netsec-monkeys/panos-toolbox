# runtime: faster session dump

- Owner: ilbernard
- Branch: feature/ilbernard/sessions-speed
- Started: 2026-12-02
- Updated: 2026-12-02

## Goal
`--dump-sessions` is too slow on tables above 100K sessions. Phase 1: cheaper SSH reading and
shorter waits. Phase 2: parallel SSH sessions (`--sessions-workers N`, default 1).
Phase 3 (XML API transport for the dump, at most 5 workers) is a later task.

## Areas touched
`src/panos_toolbox/runtime/` (ssh.py, capture.py, session_pager.py, analysis.py,
report_template.py, report_help.py), `tests/test_runtime_*`, `docs/runtime/`, `CLAUDE.md` (one line).

## Done
- Phase 1: SSH reader checks only the buffer tail, adaptive polling (2-50 ms), incremental UTF-8
  decoding, closed channel ends the wait; default `--sessions-pause` 0.05 s.
- Phase 2: `session_pager.py`, `--sessions-workers`, report rows, docs, tests.
- Local fake SSH server, 40 pages of data, 0.3 s per page: 1 session/pause 0.2 22.8 s,
  1 session 16.5 s, 2 sessions 9.0 s, 4 sessions 5.5 s. This server answers in parallel.

## Next step
Compare 1, 2 and 4 sessions on a real or lab firewall (`elapsed_s`, `dur=`, `duplicates`).

## Decisions and open questions
- Firewall response time per page and real parallelism are unknown.
- `start-at` semantics (position or session id) unconfirmed.
- When closing: fold into `claude/STATUS.md` and delete this note.

## Tests
`QT_QPA_PLATFORM=offscreen pytest`: 905 passed, 4 skipped. `ruff check`: 24 existing findings, none new.
