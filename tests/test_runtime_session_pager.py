import json
import threading
import time

import pytest
from runtime_synthetic import sessions_page

from panos_toolbox.runtime import analysis
from panos_toolbox.runtime import commands as C
from panos_toolbox.runtime.capture import Capture, CaptureConfig
from panos_toolbox.runtime.fake import FakeTransport, SimClock
from panos_toolbox.runtime.session_pager import MAX_WORKERS, Page, SessionPager
from panos_toolbox.runtime.store import CaptureReader, CaptureWriter
from panos_toolbox.runtime.transport import Clock, TransportError

PAGES = 12


def _table(pages=PAGES):
    return {C.sessions_all_cmd(1 + 1024 * i): sessions_page(1 + 1024 * i, 5) for i in range(pages)}


class Jitter(FakeTransport):
    """Answers the dump pages after a short real delay that differs from page to page."""

    def run(self, cmd, timeout=None):
        if cmd.startswith("show session all"):
            time.sleep(0.001 * (int(cmd.rsplit(" ", 1)[1]) // 1024 % 3))
        return super().run(cmd, timeout)


class Pool:
    def __init__(self, responses, cls=Jitter, refuse_after=None):
        self.responses, self.cls, self.refuse_after = responses, cls, refuse_after
        self.extras = []
        self.attempts = 0

    def __call__(self):
        self.attempts += 1
        if self.refuse_after is not None and len(self.extras) >= self.refuse_after:
            raise TransportError("SSH connection failed: refused")
        self.extras.append(self.cls(self.responses))
        return self.extras[-1]


def _capture(path, main, pool, workers, **cfg):
    cap = Capture(main, CaptureWriter(path),
                  CaptureConfig(interval=30, duration=1, dump_sessions=True, sessions_pause=0,
                                sessions_workers=workers, **cfg),
                  clock=SimClock(), reconnect=pool, out=lambda s: None)
    cap.execute()
    cap.w.close()
    return cap


def _starts(path):
    return [int(s.attrs["start"]) for s in CaptureReader(path).samples("sessions_all")]


def test_parallel_dump_matches_the_serial_one(tmp_path):
    serial = _capture(tmp_path / "s", Jitter(_table()), None, 1)
    pool = Pool(_table())
    par = _capture(tmp_path / "p", Jitter(_table()), pool, 4)
    keys = ("pages", "sessions", "duplicates", "truncated", "reason")
    assert [par.sessions_dump[k] for k in keys] == [serial.sessions_dump[k] for k in keys]
    assert par.sessions_dump["pages"] == PAGES + 3
    assert _starts(tmp_path / "p") == _starts(tmp_path / "s")  # stored in start-at order
    assert len(pool.extras) == 3 and all(t.closed for t in pool.extras)
    assert par.sessions_dump["workers_used"] == 4
    manifest = json.loads((tmp_path / "p" / "manifest.json").read_text())
    assert manifest["sessions_dump"]["workers"] == 4
    assert analysis.analyze(tmp_path / "p")["sessions_dump"]["workers"] == 4


def test_extra_sessions_are_not_opened_for_a_tiny_page_limit(tmp_path):
    pool = Pool(_table())
    cap = _capture(tmp_path / "c", Jitter(_table()), pool, 4, sessions_max_pages=3)
    assert not pool.attempts and cap.sessions_dump["truncated"]


def test_parallel_page_limit(tmp_path):
    cap = _capture(tmp_path / "c", Jitter(_table()), Pool(_table()), 3, sessions_max_pages=7)
    assert cap.sessions_dump["pages"] == 7 and cap.sessions_dump["sessions"] == 35
    assert cap.sessions_dump["reason"] == "page limit 7"


def test_refused_extra_session_is_not_retried(tmp_path):
    pool = Pool(_table(), refuse_after=1)
    cap = _capture(tmp_path / "c", Jitter(_table()), pool, 5)
    assert pool.attempts == 2 and cap.sessions_dump["workers_used"] == 2
    assert cap.sessions_dump["sessions"] == 5 * PAGES and not cap.sessions_dump["truncated"]


@pytest.mark.parametrize("failure", ["timeout", "closed"])
def test_failed_extra_session_is_dropped_and_the_page_read_again(tmp_path, failure):
    class Broken(Jitter):
        def run(self, cmd, timeout=None):
            if failure == "closed":
                raise OSError("Socket is closed")
            return "half a page", False

    pool = Pool(_table(), cls=Broken)
    cap = _capture(tmp_path / "c", Jitter(_table()), pool, 2)
    d = cap.sessions_dump
    assert d["retries"] == 1 and d["sessions"] == 5 * PAGES and not d["truncated"]


def test_page_failing_everywhere_truncates(tmp_path):
    table = _table()
    bad = C.sessions_all_cmd(1 + 1024 * 6)

    class Bad(Jitter):
        def run(self, cmd, timeout=None):
            return ("", False) if cmd == bad else super().run(cmd, timeout)

    cap = _capture(tmp_path / "c", Bad(table), Pool(table, cls=Bad), 3)
    d = cap.sessions_dump
    assert d["truncated"] and d["pages"] == 7 and d["sessions"] == 30


def test_ctrl_c_during_a_parallel_dump_closes_the_extra_sessions(tmp_path):
    # Ctrl+C reaches the calling thread: raise it while a stored page is being processed
    before = threading.active_count()
    pool = Pool(_table())
    cap = Capture(Jitter(_table()), CaptureWriter(tmp_path / "c"),
                   CaptureConfig(interval=30, duration=1, dump_sessions=True, sessions_pause=0,
                                 sessions_workers=3),
                   clock=SimClock(), reconnect=pool, out=lambda s: None)
    add = cap.w.add

    def interrupting(slug, *a, **kw):
        if kw.get("start") == 1 + 1024 * 5:
            raise KeyboardInterrupt
        return add(slug, *a, **kw)

    cap.w.add = interrupting
    cap.execute()
    assert cap.stopped_by_user and cap.sessions_dump["reason"] == "stopped by the user"
    assert pool.extras and all(t.closed for t in pool.extras)
    assert threading.active_count() == before


def test_slow_pages_retire_workers():
    def fetch(transport, start):
        slow = start > 1 + 1024 * 2  # fine on the warm-up pages, slow once in parallel
        return Page(start, "", 5.0 if slow else 0.5, "x", True)

    said = []
    pager = SessionPager(FakeTransport(), lambda: FakeTransport(), fetch, 3, 0, Clock(), said.append)
    starts = [1 + 1024 * i for i in range(30)]
    assert [p.start for p in pager.pages(starts)] == starts
    assert pager.backoffs == 2 and any("reducing to 1" in line for line in said)


def test_workers_are_bounded():
    for bad in (0, MAX_WORKERS + 1):
        with pytest.raises(ValueError):
            CaptureConfig(sessions_workers=bad)
