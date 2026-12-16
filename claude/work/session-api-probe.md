# Session byte counters over the XML API: lab probe

- Owner: ilbernard
- Branch: feature/ilbernard/session-api-probe
- Started: 2026-12-16
- Updated: 2026-12-16

## Goal
A small script that checks on a real firewall what a live "who is using the bandwidth" view
in the runtime report can rely on, before any of it is built.

## Areas touched
`scripts/lab/probe_session_api.py`, `tests/test_probe_session_api.py`

## Done

## Next step
Write the script and its synthetic test.

## Decisions and open questions
- Goal of the feature: who saturates the link now (no history). Targets up to 500k sessions,
  so filter on the firewall (`min-kb`), two passes, rate from the byte delta.
- To verify: byte field in the XML, `min-kb` with `start-at` and `count`, time per page,
  counter updates for offloaded sessions.

## Tests
Not run yet.
