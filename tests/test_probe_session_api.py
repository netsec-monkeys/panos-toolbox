"""Synthetic test of scripts/lab/probe_session_api.py (no device is contacted)."""
import importlib.util
import xml.etree.ElementTree as ET
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "probe_session_api",
    Path(__file__).resolve().parents[1] / "scripts" / "lab" / "probe_session_api.py")
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


class FakeApi:
    def __init__(self):
        self.calls = 0

    def op(self, cmd):
        node = ET.fromstring(cmd)
        if node.find("system") is not None:
            body = "<system><model>PA-TEST</model><sw-version>0.0</sw-version></system>"
        elif node.find("session/info") is not None:
            body = "<num-active>1</num-active><kbps>1000</kbps>"
        elif node.find("session/id") is not None:
            body = "<c2s-octets>10</c2s-octets>"
        elif node.findtext("session/all/filter/count") == "yes":
            body = "<member>1</member>"
        else:
            self.calls += 1
            body = ("<entry><idx>7</idx><source>192.0.2.10</source><dst>198.51.100.20</dst>"
                    f"<total-byte-count>{20_000_000 * self.calls}</total-byte-count></entry>")
        raw = f'<response status="success"><result>{body}</result></response>'.encode()
        return probe.parse(raw), raw, 0.01


def test_commands():
    assert probe.sessions_cmd() == "<show><session><all /></session></show>"
    assert "<all><start-at>1025</start-at></all>" in probe.sessions_cmd(start=1025)
    assert "<filter><min-kb>10</min-kb><start-at>1</start-at></filter>" in \
        probe.sessions_cmd(min_kb=10, start=1)


def test_delta_rates():
    before = [{"idx": "1", "total-byte-count": "1000"}]
    after = [{"idx": "1", "total-byte-count": "2000"}, {"idx": "2", "total-byte-count": "5"}]
    assert list(probe.deltas(before, after, 8, "total-byte-count").values()) == [1000.0]


def test_summary_has_no_addresses(tmp_path):
    p = probe.Probe(FakeApi(), tmp_path, say=lambda _: None)
    p.step("system", p.system)
    p.step("counts", p.counts)
    p.step("fields", lambda: p.fields(10240))
    p.step("parallel", p.parallel)
    p.step("delta", lambda: p.delta(10240, 0.01, 2))
    p.step("flow", lambda: p.flow("192.0.2.10", 0.01, 3))
    text = "\n".join(p.lines)
    assert "FAILED" not in text
    assert "byte field: total-byte-count" in text
    assert "covered by these sessions" in text
    assert "192.0.2" not in text and "198.51.100" not in text


def test_failed_step_redacts_addresses(tmp_path):
    def boom():
        raise probe.ProbeError("bad source 192.0.2.10 or 2001:db8::1")

    p = probe.Probe(FakeApi(), tmp_path, say=lambda _: None)
    p.step("boom", boom)
    assert p.lines[-1] == "  FAILED: bad source <address> or <address>"
