#!/usr/bin/env python3
"""Lab probe: what does the XML API session list offer for a live bandwidth view?

Read-only (``show`` operational commands only), standard library only:

    python scripts/lab/probe_session_api.py --host FW --user USER [--flow-src IP]

The password is read from PANOS_PASSWORD or asked interactively (SSH keys do not work with the
API). The admin role needs XML API > Operational Requests.

Output in ``output/session_probe_<time>/`` (git-ignored):
  ``summary.txt``  tag names, counts, timings and rates only: safe to share
  ``raw/``         the XML answers, with real addresses and users: keep it local

Without a test transfer, compare the sum of the rates with the firewall throughput (printed).
Optionally, to check one rate exactly, run a transfer of known speed (iperf3 -b 100M -t 300) through the firewall
and pass its source address with --flow-src.
"""
from __future__ import annotations

import argparse
import datetime as dt
import getpass
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PAGE = 1024
COUNT_THRESHOLDS_KB = (1024, 10240, 102400)
_ADDRESS_RE = re.compile(r"(?:\d{1,3}\.){3}\d{1,3}|[0-9A-Fa-f]{0,4}(?::[0-9A-Fa-f]{0,4}){2,7}")


class ProbeError(RuntimeError):
    """Failed request. The message never contains the password or the API key."""


def sessions_cmd(min_kb=None, start=None, count=False, source=None) -> str:
    """The ``show session all`` XML command."""
    root = ET.Element("show")
    allnode = ET.SubElement(ET.SubElement(root, "session"), "all")
    filtered = min_kb is not None or count or source is not None
    node = ET.SubElement(allnode, "filter") if filtered else allnode
    for tag, value in (("source", source), ("min-kb", min_kb), ("start-at", start),
                       ("count", "yes" if count else None)):
        if value is not None:
            ET.SubElement(node, tag).text = str(value)
    if node is allnode and start is None:
        allnode.clear()
    return ET.tostring(root, encoding="unicode")


class Api:
    def __init__(self, host, context, timeout=120.0):
        self.url, self.context, self.timeout = f"https://{host}/api/", context, timeout
        self.key = None

    def _post(self, params) -> bytes:
        req = urllib.request.Request(self.url, urllib.parse.urlencode(params).encode())
        if self.key:
            req.add_header("X-PAN-KEY", self.key)
        try:
            with urllib.request.urlopen(req, context=self.context, timeout=self.timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as exc:
            raise ProbeError(f"HTTP {exc.code}") from None
        except (urllib.error.URLError, OSError) as exc:
            raise ProbeError(f"connection failed: {getattr(exc, 'reason', exc)}") from None

    def login(self, user, password):
        root = parse(self._post({"type": "keygen", "user": user, "password": password}))
        self.key = root.findtext("result/key")
        if not self.key:
            raise ProbeError("no API key in the answer")

    def op(self, cmd):
        """Returns ``(xml root, raw bytes, seconds)``."""
        started = time.monotonic()
        raw = self._post({"type": "op", "cmd": cmd})
        seconds = time.monotonic() - started
        return parse(raw), raw, seconds


def parse(raw: bytes):
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        raise ProbeError("the answer is not XML") from None
    if root.get("status") != "success":
        msg = " ".join(t.strip() for t in root.itertext() if t.strip())
        raise ProbeError(f"API error {root.get('code', '')}: {msg[:200]}")
    return root


def entries(root) -> list[dict]:
    return [{c.tag: (c.text or "").strip() for c in e} for e in root.findall("result/entry")]


def byte_field(rows) -> str | None:
    tags = {t for r in rows for t in r}
    if "total-byte-count" in tags:
        return "total-byte-count"
    return next((t for t in sorted(tags) if "byte" in t), None)


def key_of(row):
    return tuple(row.get(t, "") for t in ("idx", "id", "source", "sport", "dst", "dport",
                                          "proto", "start-time"))


def number(text) -> int | None:
    try:
        return int(str(text).strip())
    except ValueError:
        return None


def deltas(before, after, seconds, field) -> dict:
    """Rates between two passes: ``{session key: bit/s}`` for sessions seen in both."""
    old = {key_of(r): number(r.get(field)) for r in before}
    out = {}
    for row in after:
        a, b = old.get(key_of(row)), number(row.get(field))
        if a is not None and b is not None and b >= a and seconds > 0:
            out[key_of(row)] = (b - a) * 8 / seconds
    return out


class Probe:
    def __init__(self, api, outdir: Path, say=print):
        self.api, self.raw, self.say_fn = api, outdir / "raw", say
        self.raw.mkdir(parents=True, exist_ok=True)
        self.lines: list[str] = []
        self.n = 0

    def say(self, text):
        self.lines.append(text)
        self.say_fn(text)

    def op(self, label, cmd):
        root, raw, seconds = self.api.op(cmd)
        self.n += 1
        (self.raw / f"{self.n:03d}_{label}.xml").write_bytes(raw)
        return root, len(raw), seconds

    def step(self, title, func):
        """A failed step is reported and the probe goes on."""
        self.say(f"\n== {title}")
        try:
            func()
        except ProbeError as exc:
            self.say(f"  FAILED: {_ADDRESS_RE.sub('<address>', str(exc))}")

    def system(self):
        root, _, _ = self.op("system", "<show><system><info></info></system></show>")
        for tag in ("model", "sw-version", "multi-vsys"):
            self.say(f"  {tag}: {root.findtext(f'result/system/{tag}', '?')}")
        root, _, _ = self.op("session_info", "<show><session><info></info></session></show>")
        for el in root.find("result"):
            if el.tag in ("num-active", "num-max", "kbps") or "offload" in el.tag:
                self.say(f"  {el.tag}: {el.text}")

    def counts(self):
        for kb in (None, *COUNT_THRESHOLDS_KB):
            root, _, s = self.op(f"count_{kb or 0}", sessions_cmd(min_kb=kb, count=True))
            values = [t.strip() for t in root.find("result").itertext() if t.strip()]
            shape = sorted({el.tag for el in root.find("result").iter()})
            numbers = [v for v in values if v.isdigit()]
            self.say(f"  min-kb {kb or '-'}: {numbers or 'no number'} in {s:.2f}s, tags {shape}")

    def page(self, label, **kw):
        root, size, s = self.op(label, sessions_cmd(**kw))
        rows = entries(root)
        self.say(f"  {label}: {len(rows)} entries, {size / 1024:.0f} KB, {s:.2f}s")
        return rows

    def fields(self, min_kb):
        plain = self.page("unfiltered_page1", start=1)
        self.say(f"  entry tags: {sorted({t for r in plain for t in r})}")
        self.say(f"  byte field: {byte_field(plain) or 'NONE'}")
        first = self.page("filtered_page1", min_kb=min_kb, start=1)
        field = byte_field(first)
        if field:
            below = sum((number(r.get(field)) or 0) < min_kb * 1024 for r in first)
            self.say(f"  entries below min-kb {min_kb}: {below} (0 = filter applied)")
        second = self.page("filtered_page2", min_kb=min_kb, start=PAGE + 1)
        common = {key_of(r) for r in first} & {key_of(r) for r in second}
        self.say(f"  entries in both filtered pages: {len(common)}")

    def parallel(self):
        for workers in (1, 2):
            started = time.monotonic()
            with ThreadPoolExecutor(workers) as pool:
                list(pool.map(lambda i: self.api.op(sessions_cmd(start=i * PAGE + 1)), range(4)))
            self.say(f"  4 pages, {workers} worker(s): {time.monotonic() - started:.2f}s")

    def filtered_pass(self, label, min_kb, max_pages):
        rows, started = [], time.monotonic()
        for i in range(max_pages):
            page = self.page(f"{label}_p{i + 1}", min_kb=min_kb, start=i * PAGE + 1)
            rows += page
            if len(page) < PAGE:
                break
        else:
            self.say(f"  stopped at {max_pages} pages: raise --min-kb")
        return rows, started

    def delta(self, min_kb, interval, max_pages):
        before, t0 = self.filtered_pass("pass1", min_kb, max_pages)
        time.sleep(max(0.0, interval - (time.monotonic() - t0)))
        after, t1 = self.filtered_pass("pass2", min_kb, max_pages)
        field = byte_field(before + after)
        if not field:
            self.say("  no byte field: rates cannot be computed")
            return
        rates = deltas(before, after, t1 - t0, field)
        self.say(f"  interval {t1 - t0:.1f}s, sessions {len(before)} -> {len(after)}, "
                 f"matched {len(rates)}, moving {sum(v > 0 for v in rates.values())}")
        total = sum(rates.values())
        self.say(f"  sum of matched rates: {total / 1e6:.1f} Mbit/s")
        root, _, _ = self.op("session_info_after",
                             "<show><session><info></info></session></show>")
        kbps = number(root.findtext("result/kbps"))
        if kbps:
            self.say(f"  firewall throughput: {kbps / 1000:.1f} Mbit/s, "
                     f"covered by these sessions: {total / (kbps * 1000):.0%}")

    def flow(self, source, interval, samples):
        """Follows the largest session of one source: how often do its counters move?"""
        previous = None
        for i in range(samples):
            root, _, _ = self.op(f"flow_{i}", sessions_cmd(source=source))
            now, rows = time.monotonic(), entries(root)
            field = byte_field(rows)
            if not rows or not field:
                self.say("  no session or no byte field for this source")
                return
            top = max(rows, key=lambda r: number(r.get(field)) or 0)
            total = number(top.get(field)) or 0
            if previous and previous[0] == key_of(top):
                secs = now - previous[2]
                self.say(f"  sample {i}: +{total - previous[1]} bytes in {secs:.1f}s = "
                         f"{(total - previous[1]) * 8 / secs / 1e6:.1f} Mbit/s")
            elif i == 0:
                self.detail(top, total)
            previous = (key_of(top), total, now)
            if i < samples - 1:
                time.sleep(interval)

    def detail(self, row, total):
        sid = number(row.get("idx") or row.get("id"))
        if sid is None:
            self.say("  no session id tag in the entry")
            return
        root, _, _ = self.op("session_id", f"<show><session><id>{sid}</id></session></show>")
        found = {el.tag: (el.text or "").strip() for el in root.iter()
                 if "offload" in el.tag or "byte-count" in el.tag or el.tag in ("c2s-octets",
                                                                                "s2c-octets")}
        self.say(f"  list total: {total}; show session id: {found or 'no byte/offload tags'}")


def build_parser():
    p = argparse.ArgumentParser(prog="probe_session_api.py", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--host", required=True)
    p.add_argument("--user", required=True)
    p.add_argument("--min-kb", type=int, default=10240, help="threshold of the filtered passes")
    p.add_argument("--interval", type=float, default=30.0, help="seconds between the two passes")
    p.add_argument("--max-pages", type=int, default=10, help="page cap of a filtered pass")
    p.add_argument("--flow-src", help="source address of the test transfer")
    p.add_argument("--flow-samples", type=int, default=7)
    p.add_argument("--flow-interval", type=float, default=10.0)
    p.add_argument("--skip-parallel", action="store_true")
    p.add_argument("--ca-file", help="CA bundle for the firewall certificate")
    p.add_argument("--insecure", action="store_true", help="no certificate check (lab only)")
    p.add_argument("--out", default="output")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    context = ssl.create_default_context(cafile=args.ca_file)
    if args.insecure:
        context.check_hostname, context.verify_mode = False, ssl.CERT_NONE
    password = os.environ.get("PANOS_PASSWORD") or getpass.getpass("Password: ")
    api = Api(args.host, context)
    try:
        api.login(args.user, password)
    except ProbeError as exc:
        print(f"login failed: {exc}", file=sys.stderr)
        return 1
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    outdir = Path(args.out) / f"session_probe_{stamp}"
    probe = Probe(api, outdir)
    try:
        probe.step("System", probe.system)
        probe.step("Session counts by min-kb", probe.counts)
        probe.step("Fields and paging", lambda: probe.fields(args.min_kb))
        if not args.skip_parallel:
            probe.step("Parallel requests", probe.parallel)
        probe.step("Two filtered passes", lambda: probe.delta(
            args.min_kb, args.interval, args.max_pages))
        if args.flow_src:
            probe.step("Test transfer", lambda: probe.flow(
                args.flow_src, args.flow_interval, args.flow_samples))
    finally:
        summary = outdir / "summary.txt"
        summary.write_text("\n".join(probe.lines) + "\n", encoding="utf-8")
        print(f"\nShare only: {summary}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
