"""Fetches the pages of the session dump, one at a time or over parallel sessions.

The pages are always handed back in ``start-at`` order, so the caller (storage, counting, end of
table) behaves the same with any number of workers. The first :data:`WARMUP_PAGES` pages are read
on the main session alone: they give the reference latency of a single command, and the extra
sessions are only opened when the table goes beyond them. When the median page time later grows
far beyond that reference, the firewall is queueing the commands instead of serving them in
parallel, and one worker is retired (they are not added back).

Standard library only. Worker threads only run ``transport.run``; everything else, including
``Ctrl+C``, stays on the calling thread.
"""
from __future__ import annotations

import contextlib
import statistics
from collections import deque
from collections.abc import Iterator, Sequence
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import dataclass
from typing import Callable

from .transport import Clock, Transport, TransportError

MAX_WORKERS = 5
WARMUP_PAGES = 3
SLOW_FACTOR = 3.0  # a worker is retired when the median page time exceeds this times the reference
SLOW_MARGIN_S = 1.0  # ... and is also this many seconds above it (ignores jitter on fast answers)
POLL_S = 0.2  # bounded waits keep Ctrl+C responsive (also on Windows)
CLOSE_GRACE_S = 5.0


@dataclass
class Page:
    start: int
    stamp: str
    dur: float
    text: str
    ok: bool


Fetch = Callable[[Transport, int], Page]


class SessionPager:
    def __init__(self, main: Transport, open_transport: Callable[[], Transport] | None,
                 fetch: Fetch, workers: int, pause: float, clock: Clock,
                 say: Callable[[str], None]):
        self.main = main
        self.open_transport = open_transport
        self.fetch = fetch
        self.workers = workers
        self.pause = pause
        self.clock = clock
        self.say = say
        self.workers_used = 1
        self.retries = 0
        self.backoffs = 0

    def _paced(self, transport: Transport, start: int, delay: bool) -> Page:
        if delay and self.pause:
            self.clock.sleep(self.pause)
        return self.fetch(transport, start)

    def pages(self, starts: Sequence[int]) -> Iterator[Page]:
        """Pages of ``starts`` in order. Close the generator to release the extra sessions."""
        head = starts if self.workers <= 1 else starts[:WARMUP_PAGES]
        durations = []
        for i, start in enumerate(head):
            page = self._paced(self.main, start, i > 0)
            durations.append(page.dur)
            yield page
        rest = starts[len(head):]
        if rest:
            yield from self._parallel(rest, statistics.median(durations))

    def _open_extras(self, wanted: int, extras: list) -> None:
        if not self.open_transport:
            return
        for _ in range(wanted):
            try:
                extras.append(self.open_transport())
            except (TransportError, OSError) as exc:
                # no further attempts: repeated failed logins could lock the account
                self.say(f"  extra session not opened ({exc}): going on with {len(extras) + 1}")
                return

    def _parallel(self, starts: Sequence[int], reference: float) -> Iterator[Page]:
        extras: list[Transport] = []
        executor = None
        running: dict = {}  # future -> (index, transport)
        try:
            self._open_extras(min(self.workers, len(starts)) - 1, extras)
            idle = [*extras, self.main]
            size = active = alive = len(idle)
            self.workers_used = size
            if size > 1:
                self.say(f"  reading with {size} parallel sessions")
            executor = ThreadPoolExecutor(max_workers=size)
            done: dict[int, Page] = {}
            retry: deque = deque()
            retried: set = set()
            recent: deque = deque()
            submitted = wanted = 0
            while wanted < len(starts):
                while idle and len(running) < active:
                    if retry:
                        index = retry.popleft()
                    elif submitted < len(starts) and submitted - wanted < 2 * size:
                        index = submitted  # bounded read-ahead
                        submitted += 1
                    else:
                        break
                    transport = idle.pop()
                    future = executor.submit(self._paced, transport, starts[index], True)
                    running[future] = (index, transport)
                if wanted in done:
                    yield done.pop(wanted)
                    wanted += 1
                    continue
                finished, _ = wait(list(running), timeout=POLL_S, return_when=FIRST_COMPLETED)
                for future in finished:
                    index, transport = running.pop(future)
                    try:
                        page = future.result()
                    except Exception as exc:  # noqa: BLE001  # any failure of one session
                        page = Page(starts[index], "", 0.0, "", False)
                        self.say(f"  start-at {starts[index]}: {type(exc).__name__}")
                    if not page.ok and alive > 1 and index not in retried:
                        # that session is not trusted any more: read the page again on another
                        alive -= 1
                        active = min(active, alive)
                        retried.add(index)
                        retry.append(index)
                        self.retries += 1
                        self.say(f"  start-at {page.start} failed: retrying on another session "
                                 f"({alive} left)")
                        continue
                    idle.insert(0, transport)
                    done[index] = page
                    recent.append(page.dur)
                    if len(recent) >= max(4, 2 * active):
                        median = statistics.median(recent)
                        recent.clear()
                        if active > 1 and median > max(SLOW_FACTOR * reference,
                                                       reference + SLOW_MARGIN_S):
                            active -= 1
                            self.backoffs += 1
                            self.say(f"  pages are slowing down ({median:.1f} s, was "
                                     f"{reference:.1f} s): reducing to {active} parallel sessions")
        finally:
            if executor is not None:
                for future in running:
                    future.cancel()
                with contextlib.suppress(Exception):
                    wait(list(running), timeout=CLOSE_GRACE_S)
            for transport in extras:  # also aborts a read still waiting on that session
                transport.close()
            if executor is not None:
                executor.shutdown(wait=True)
