<p align="center">
  <img src="assets/branding/netsec-monkeys-logo.png" alt="netsec-monkeys logo" width="220">
</p>

# panos-toolbox

Scripts to manage Palo Alto Networks firewalls (PAN-OS / Panorama) and
Strata Cloud Manager (SCM), exposed through one CLI: `panos-toolbox <area> <tool>`.

| Area        | Purpose                                   | Dependency       |
|-------------|-------------------------------------------|------------------|
| `firewall/` | PAN-OS firewall and Panorama automation   | `pan-os-python` (+ `PySide6` for the console) |
| `scm/`      | Strata Cloud Manager automation           | `pan-scm-sdk`    |
| `tsf/`      | Offline Tech Support File analysis        | none (stdlib)    |
| `gp/`       | Offline GlobalProtect client log analysis | none (stdlib)    |
| `runtime/`  | Live firewall sampling over SSH + offline report | `paramiko` (capture only; the report is stdlib) |

## Quick start (no install)

The three scripts in `scripts/` run straight from a checkout with Python 3.9+; run them from the
repository root. Only the live capture needs a third-party package.

| Script | Input | Needs | Default output |
|--------|-------|-------|----------------|
| [`tsf_analyzer.py`](#tsf-analyzer) | Tech Support File | standard library | `./output/` |
| [`gp_analyzer.py`](#globalprotect-log-analyzer) | GlobalProtect client log bundle | standard library | next to each input |
| [`runtime_analyzer.py`](#runtime-analyzer) | live firewall (SSH) or capture folder | `paramiko` (capture only) | `./runtime_<host>_<UTC>/` and its report |

```bash
git clone https://github.com/netsec-monkeys/panos-toolbox
cd panos-toolbox
```

Every report is one offline HTML file; `--open` opens it in the default browser and `-h` lists all
the options of a script. Reports show data from the input in clear text (such as host names,
addresses or user names): check them before sharing.

### TSF analyzer

```bash
python scripts/tsf_analyzer.py tsf1.tgz --open                    # one TSF, report in ./output/
python scripts/tsf_analyzer.py before.tgz after.tgz -o reports    # one report each + reports/index.html
python scripts/tsf_analyzer.py path/to/extracted_tsf/             # an already extracted TSF
python scripts/tsf_analyzer.py cli_output.txt                     # saved POW or interface counter output
```

- **Input:** `.tgz` / `.tar.gz` TSFs, extracted TSF directories (with `var/log/pan` inside), a
  single `dp-monitor.*` file, or a text file with the output of
  `debug dataplane pow performance` or of the interface counter commands (see
  [Interface Errors tab](#interface-errors-tab)).
- **Output:** `<name>_throughput.html` when `dp-monitor` samples are found; otherwise the suffix
  tells what was found (`_pow`, `_interfaces`, `_dphealth`, `_mp`, `_sys`, or `_tsf` for several
  kinds). With more than one input, `index.html` summarizes them.
- **Views:** the report opens on Dataplane Analysis, Management plane and System health; tick
  **Advanced** for POW performance, Interface Errors and Source coverage. A tab appears only when
  the input holds its data.
- **Tuning:** finding thresholds use the `--pow-*`, `--if-*`, `--dp-*`, `--mp-*` and `--sys-*`
  options, for example `--dp-session-util-warn 80`.

### GlobalProtect log analyzer

In the GlobalProtect app use **Collect Logs**, then pass the resulting zip (or the folder it
extracts to):

```bash
python scripts/gp_analyzer.py GlobalProtectLogs.zip --open        # report next to the zip
python scripts/gp_analyzer.py first.zip second.zip -o reports     # one report per bundle
python scripts/gp_analyzer.py GlobalProtectLogs.zip --gp-recent-days 14
```

- **Input:** Windows bundles only.
- **Output:** `<bundle name>_gp.html` next to each input, or in the `-o` directory.
- **Report:** summary, client configuration, connection timeline, findings and source coverage.
- **Tuning:** `--chain-gap S` and the `--gp-*` thresholds; `--debug` shows the full traceback of an
  unexpected error.

Details: [docs/gp/analyzer.md](docs/gp/analyzer.md).

### Runtime analyzer

The capture samples a firewall over SSH, then builds the report by itself. It needs `paramiko`:

```bash
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install paramiko
```

```bash
python scripts/runtime_analyzer.py --host FW --user USER --open             # 120 s (default)
python scripts/runtime_analyzer.py --host FW --user USER --duration 600     # 10 minutes
python scripts/runtime_analyzer.py --host FW --user USER --duration 0       # until Ctrl+C
python scripts/runtime_analyzer.py --host FW --user USER --key-file path/to/key --interval 60 --outdir captures
```

- **Before you start:** the capture turns `session inflight_monitoring` on and always leaves it
  **off** at the end, even if it was on before. Use `--no-inflight-monitoring` to leave it
  untouched.
- **Login:** the password (or key passphrase) is asked at the prompt, never taken on the command
  line. An SSH host key missing from your `known_hosts` is rejected; after checking that you are
  reaching the right device, `--accept-new-hostkey` accepts it for that run.
- **Stop:** Ctrl+C ends the capture cleanly and the report is still built.
- **Output:** the raw outputs go to `runtime_<host>_<UTC>/` in the current folder (or in
  `--outdir`), and `runtime_<host>_<UTC>_runtime.html` is written next to that folder.

To build the report again from an existing capture (standard library only, no `paramiko`):

```bash
python scripts/runtime_analyzer.py report runtime_FW_20260101T000000Z --open
python scripts/runtime_analyzer.py report runtime_FW_20260101T000000Z -o reports --threshold session_util_warn=80
```

Details: [docs/runtime/analyzer.md](docs/runtime/analyzer.md).

## Install

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e '.[all,dev]'      # or only '.[console]' / '.[firewall]' / '.[runtime]' / '.[scm]'
cp .env.example .env             # then fill in credentials
```

To use `panos-toolbox` from anywhere without managing a venv, install it with
[pipx](https://pipx.pypa.io): `pipx install '.[all]'`. The `scm` area needs Python 3.10+
(`pan-scm-sdk`); everything else works on 3.9+.

## Tools

| Command | Description |
|---------|-------------|
| `panos-toolbox firewall console [--profiles-file FILE]` | Desktop GUI (Windows/macOS/Linux, needs `.[console]`): log in to Panorama with username/password, list the managed firewalls (filter by any column) and run actions on the selection, all proxied through Panorama. First action: Reboot. Saved connection profiles never contain passwords. See [docs/console/](docs/console/) |
| `panos-toolbox tsf analyze <tsf.tgz ...> [-o DIR] [--open] [--pow-*] [--if-*] [--dp-*] [--mp-*] [--sys-*]` | Interactive HTML report (throughput, pps, cps, sessions, CPU by group) from a TSF's `dp-monitor.*` files, plus a POW performance tab from `debug dataplane pow performance` output in `tmp/cli/*.txt` (workgroups, functions, histograms, per-core view, heuristic anomaly flags); an Interface Errors tab from `show counter interface all` / `show interface ...` output (per-interface physical, hardware and flow drop counters, link state, flags, cross-check with the global counters); Management plane and System health tabs from the `mp-monitor.*` files, CLI dump and logs; every tab and panel has its own collapsible help and counter names show a glossary tooltip; output goes to `./output/` by default |
| `panos-toolbox gp analyze <GlobalProtectLogs.zip ...> [-o DIR] [--open] [--chain-gap S] [--gp-*] [--debug]` | Interactive HTML report from the "Collect Logs" bundle of a GlobalProtect Windows client: client configuration with a freshness badge per source, connection attempt timeline (logins and auto-restores, outcomes, error texts, phase steps where detailed logs exist, retry storms), automatic findings and source coverage; every tab has its own collapsible help. The report contains user and host names in clear text. See [docs/gp/analyzer.md](docs/gp/analyzer.md) |
| `panos-toolbox runtime capture --host H --user U [--interval S] [--duration S] [--key-file F]` | Samples a firewall over SSH: every X s the POW performance, global counter delta, session info, resource monitor and management load; every X/6 s ingress-backlogs, packet-buffer-protection and its latency, with `show session id` for each real offender. Inflight monitoring is switched on for the capture and always left OFF. The password is asked at the prompt. Needs `.[runtime]`. See [docs/runtime/analyzer.md](docs/runtime/analyzer.md) |
| `panos-toolbox runtime report <capture folder ...> [-o DIR] [--open] [--threshold KEY=VALUE]` | One offline HTML report from a capture folder: POW per interval, counters, ingress backlogs, packet buffer, sessions, resource monitor, findings. Standard library only. The report contains firewall counters and session details in clear text |

Run `panos-toolbox` with no arguments for the full list.

### POW performance tab

The POW tab reads `debug dataplane pow performance all` output found (by content) in `tmp/cli/*.txt`
of a TSF, or in a plain text file given directly (with or without the command line and CLI prompts;
`tests/data/pow_performance_sample.txt` is an example). Pre-9.1 output (`max-us avg-us count` only) is
handled: `total-us` is computed and the accumulated parts are hidden. If several dataplanes are present
only the first is analysed, with a warning. Counters named `*_latency` are not CPU time: they are left
out of rankings, shares and roll-ups and listed in their own panel. All-zero counters and glossary
families are hidden until "hide rows without calls" is unticked.

There is no global help page: each tab and panel has its own collapsed "? Help" text. Hover or focus any
counter name or column header for a tooltip with its category, confidence code and meaning.

**Counter glossary.** `src/panos_toolbox/tsf/pow_glossary.py` holds the meaning of each counter. It is
**partly inferred**; every entry carries a confidence code:

| Code | Meaning |
|------|---------|
| `D` | Documented by a Palo Alto source |
| `G` | Category documented; meaning inferred from the name |
| `I` | Inferred from the name only (hypothesis) |
| `U` | Unknown. Shown as "no known meaning"; an active one raises an `UNKNOWN` flag so it can be reported |

**Thresholds.** The flags are heuristics (`POW_THRESHOLDS` in `pow_perf.py`; the flag reference is in the
help of the Findings panel). Override any of them per run with `--pow-<name>` (underscores become dashes), for
example `--pow-share-warn 15`. Defaults:

| Option | Default |
|--------|---------|
| `--pow-top-n` | 5 |
| `--pow-share-warn` | 10 |
| `--pow-share-crit` | 30 |
| `--pow-max-spike-abs-us` | 10000 |
| `--pow-max-spike-ratio` | 50 |
| `--pow-max-spike-crit-us` | 100000 |
| `--pow-min-count` | 10 |
| `--pow-drift-ratio` | 2 |
| `--pow-drift-crit-ratio` | 5 |
| `--pow-drift-min-avg-us` | 5 |
| `--pow-high-avg-us` | 1000 |
| `--pow-high-avg-us-decrypt` | 10000 |
| `--pow-category-dominance` | 50 |
| `--pow-core-imbalance-ratio` | 2 |
| `--pow-min-active-cores` | 3 |
| `--pow-hist-tail-us` | 10000 |
| `--pow-hist-tail-crit-us` | 100000 |
| `--pow-hist-tail-share` | 1 |
| `--pow-latency-high-us` | 1000 |
| `--pow-decrypt-share-warn` | 15 |
| `--pow-hist-slow-us` | 1000 |
| `--pow-hist-slow-share` | 5 |
| `--pow-hist-slow-min-count` | 10 |

### Interface Errors tab

The Interface Errors tab reads, by content, the interface counter outputs found in `tmp/cli/*.txt` of a
TSF or in a plain text file given directly (`tests/data/interface_errors_sample.txt` is a trimmed
example). Commands used, all optional (a missing one is skipped with a warning):

| Command | Used for |
|---------|----------|
| `show counter interface all` | Physical (MAC), hardware (CPU) and logical/flow counters per interface |
| `show interface ethernetX/Y` | Link speed/duplex/state, zone, address and the detailed physical counters (CRC, fifo overrun, collisions...) |
| `show interface all` | Link table and logical interface table (zone, virtual router, tag, address) |
| `show system info`, `show clock` | Hostname, model, version, uptime, capture time |
| `show counter global` | Cross-check of the per-interface sums with the global drop counters |
| `show transceiver all`, `show lacp aggregate-ethernet all` | Shown when they hold data |

All counters are cumulative since boot, so the report shows the uptime and raises `UPTIME_SHORT` when it
is below one hour. The main table has one row per interface (physical, `ae`, sub-interfaces, tunnel,
vlan, loopback) with link, zone, address, traffic, every non-zero error counter in three column groups,
the drop percentage and flags; by default only interfaces with issues are listed, and it can be
filtered, sorted and exported to CSV. Flags (`PHY_ERRORS`, `DROP_PCT`, `NO_ROUTE`, `ARP_NOT_FOUND`,
`FLOW_STATE_CHECK`, `IP_SPOOF`, `LINK_HALF_DUPLEX`...) are heuristics whose thresholds
(`IF_THRESHOLDS` in `interface_errors.py`) can be overridden with `--if-<name>`, for example
`--if-drop-pct-warn 2`. The flag reference and the meaning of every counter are in the help of the tab;
counter names and column headers show the same glossary tooltip as the POW tab
(`src/panos_toolbox/tsf/if_glossary.py`, with the same confidence codes). Reports with only interface
data are written as `<name>_interfaces.html`; with POW data too, as `<name>_tsf.html`.

## HTML reports

Every report is one offline HTML file. At the top it has a **System / Light / Dark** theme switch;
System (the default) follows the operating system, and the choice is remembered by the browser.
Below it, the credits box with the organization logo stays visible while scrolling, see-through
until pointed at. Printing always uses the light theme.

## Layout

```
src/panos_toolbox/
  cli.py          single entry point and tool registry
  common/         config (env/.env credentials), logging, per-user paths, report credits, themes, charts and logo
  firewall/       PAN-OS tools + client.py
    console/      Panorama desktop GUI (core/ logic, actions/ plugins, gui/ Qt)
  scm/            SCM tools + client.py
  tsf/            offline TSF tools (analyzer.py, pow_perf.py, pow_glossary.py, interface_errors.py, if_glossary.py, report_*.py)
  gp/             offline GlobalProtect log tools (bundle.py, logs.py, client_config.py, timeline.py, checks.py, analyzer.py, report_*.py)
  runtime/        firewall sampling over SSH (capture.py, ssh.py, store.py) and its offline report (parse_*.py, analysis.py, analyzer.py, report_*.py)
assets/branding/  organization logo (see its README)
scripts/          zero-install launchers (run from a checkout)
tests/            pytest suite (no real devices)
docs/             contributor docs (docs/console/ for the console tool, docs/gp/ for the GlobalProtect analyzer, docs/runtime/ for the runtime analyzer)
CLAUDE.md         context file for Claude Code sessions
```

See [docs/adding-a-tool.md](docs/adding-a-tool.md) to add a script.

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md) for the shared workflow.

```bash
pytest
ruff check .
```

## Credits

Authors:

- [Alberto Bernardi](https://www.linkedin.com/in/alberto-bernardi/)
- [Manuel Vettorello](https://www.linkedin.com/in/manuel-vettorello/)

## License

AGPL-3.0 — see [LICENSE](LICENSE).
