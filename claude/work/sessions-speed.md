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
`src/panos_toolbox/runtime/` (ssh.py, capture.py, analysis.py, fake.py), `scripts/runtime_analyzer.py`,
`tests/test_runtime_*`, `docs/runtime/`.

## Done
- Analysis: pages are read serially with a fixed 0.2 s pause; the SSH reader reprocesses the
  whole buffer on every chunk and polls every 50 ms.

## Next step
Implement phase 1 in `ssh.py`.

## Decisions and open questions
- Firewall response time per page on a real device is still unknown (`dur=` in `raw/sessions_all`).
- `start-at` semantics (position or session id) unconfirmed; many duplicates would suggest id.

## Tests
Not run yet.
