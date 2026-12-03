# gp-analyzer: attempt grouping fixes

- Owner: ilbernard
- Branch: feature/ilbernard/gp-attempt-grouping
- Started: 2026-12-03
- Updated: 2026-12-03

## Goal
Fix wrong grouping found by checking a report against its bundle logs:
1. Portal configuration refreshes appear as login attempts (event log).
2. A login ending on the internal network stays open until a much later tunnel.
3. One attempt split when event and service log starts differ by slightly more than the match tolerance.
4. A refresh left open absorbs a later failure (counted twice).
5. Tunnels of auto-reconnects are listed as gateway switches of the previous login.
6. Auto-reconnects back-dated into the previous attempt (overlapping rows).

## Areas touched
`src/panos_toolbox/gp/timeline.py`, `tests/test_gp_timeline.py`, `docs/gp/`, `claude/STATUS.md`

## Done
- Analysis.

## Next step
Implement the fixes with synthetic tests.

## Decisions and open questions
- Bursts of failed logins after unlock stay separate rows (current rule) until the maintainer decides.

## Tests
Not run yet.
