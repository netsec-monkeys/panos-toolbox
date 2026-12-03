# panos-toolbox: STATUS

Updated: 2026-12-03. **Single restart point**: read this file first and open other documents
only for detail. State of `develop`, at most one page. Rules: `.claude/rules/memory.md`.
Running tasks: open pull requests and their `claude/work/` notes.

## Now

- `develop` is ahead of `main`, not released yet (930 tests passed, 4 skipped, on 2026-12-03).
- Latest: gp-analyzer attempt grouping fixed (portal refreshes are not logins; internal-network
  and reconnect handling) and PanGPS section headings in the report; faster runtime session dump (cheaper SSH reading, `--sessions-workers` 1-5, default
  pause 0.05 s); README with logo and a quick start for each of the three scripts;
  the `scripts/runtime_analyzer.py` help lists every capture and report option;
  runtime report POW tab: every function and group with the accumulated `ac-*` figures and the TSF
  flags (also with a single sample), category summary, histograms with `--pow-all`.
- Reports were checked in Chrome with synthetic data only.
- Next: verification on real TSFs and captures.

## Tools

| Tool | State | Next step |
|---|---|---|
| tsf-analyzer | in `main`, includes Dataplane Analysis | verify on real TSFs |
| gp-analyzer | phases 1 and 2 in `main`; grouping fixes and sections in `develop` | check grouping on more bundles |
| runtime-analyzer | in `main` (session dump, `--foreign-samples`, new report); faster dump in `develop` | verify the report on a real capture; record the lab validation |
| Panorama console | see `docs/console/roadmap.md` | pre-reboot check, version report, optional TLS pinning |

## Open points

**tsf**: global counters over time postponed (need an anonymised `dp-monitor` extract to see
whether periodic snapshots exist). Kernel events without offset have no marker. Size and speed
of the new tab on large TSFs not measured. Multi-DP not verified (needs a PA-5200/7000 TSF);
order of the 15 per-second values; POW/Interfaces findings counted per row; origin of the 898
commit windows (PA-5410); non-core files counted in `CORE_FILES`; no threshold in the
per-minute average heatmap; dataplane table wide at 1536 px. Summary, findings and raw tables
still use only the history before the first capture (charts do not).

**console**: decide on Internet calls for the version report (proposal: only on explicit
action); `docs/tsf/roadmap.md` plan not saved yet.

**gp**: never seen: SSL fallback, macOS/Linux, a complete SAML client bundle. 33 abandoned
attempts on the first sample not re-checked; the 100% agreement on the second validation bundle
is only partly covered by the review; real host names can appear in the report; a `--redact`
option is possible. Grouping: bursts of failed logins after unlock stay separate rows (decision
open); auto-reconnects across sleep can exceed 30 minutes; a SAML timeout can show as cancelled,
a wait for gateway SAML as abandoned; the "DNS servers (tunnel)" setting may disagree with the
state at collection.

**runtime**: session dump speed judged good by the maintainer, but no figures from a real
firewall are recorded (page time, gain per worker, management plane load); `start-at` semantics
(position or session id) unconfirmed. To verify on a lab: text of `show session inflight_monitoring status`; row order
of `resource-monitor`; external delta sampler; inflight warning, sorting, filters, tooltips.
Real offenders and extended PBP tested with synthetic data only. HTML size and zoom on large
captures not measured. Postponed: XML API (also via Panorama; first use: the session dump, at most 5 parallel calls),
physical firewall.

## Constraints to keep (runtime)

- Inflight monitoring: `yes` at the start, always `no` at the end, warn if not confirmed.
- `show session id` only for real `ingress-backlogs` offenders (id < 2^31), not PBP sessions.
