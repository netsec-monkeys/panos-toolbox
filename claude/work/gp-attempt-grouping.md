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
`src/panos_toolbox/gp/`, `src/panos_toolbox/common/report_theme.py`, `tests/test_gp_timeline.py`, `docs/gp/`, `claude/STATUS.md`

## Done
- Fixes 1 to 6 in `timeline.py` with synthetic tests; `docs/gp/` updated.
- Also: `Gateway count is 0 for internal network` ends a reconnect as internal; unrelated error
  records no longer stretch an attempt beyond the chain gap.

- Checked on a full bundle with event logs: failed daily refreshes no longer open attempts, an
  invalid portal followed by a tunnel is one connected login, every tunnel line has a row.

- Report: PanGPS `----name----` section markers highlighted in the attempt steps.

## Next step
Maintainer tests the branch on a full bundle (with `pan_gp_event.log`). Before marking the PR ready:
merge `origin/develop`, run the tests, update `claude/STATUS.md`, delete this note.

## Decisions and open questions
- Bursts of failed logins after unlock stay separate rows (current rule) until the maintainer decides.
- Auto-reconnects longer than 30 minutes remain where the client waited across sleep.
- Not part of this task: the "DNS servers (tunnel)" key setting may disagree with the state at
  collection; a SAML timeout shown as cancelled; an attempt waiting for gateway SAML shown as
  abandoned.

## Tests
930 passed, 4 skipped; `ruff check` on the gp files clean.
