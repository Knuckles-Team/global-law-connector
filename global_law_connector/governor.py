"""Serialized child calls with a bounded queue: honest refusal past depth (R005).

One supervised child serves one call at a time; arrivals queue behind it. A
call that finds the queue at its depth bound is refused at once with the
connector's stable code — no call is ever dropped silently. Pacing spaces
call starts, and the per-call timeout covers the upstream's own caps. Arbora
admission and capacity guards bind at the fleet layer; this governor is the
connector's own bound.
"""

from __future__ import annotations

import threading
import time
from typing import TYPE_CHECKING, Any

from scion_sdk.exceptions import RefusalError

if TYPE_CHECKING:  # pragma: no cover - the child session type, for hints only
    from .api_client import ChildConfig, ChildSession

#: The child's own caps the per-call timeout must cover (R005): the upstream's
#: slowest request budgets (case law 60 s, scan-alone 60 s) stay under the
#: connector's default timeout.
UPSTREAM_CALL_CAP_S = 60.0

#: The refusal codes the governor declares (the tool-use contract names them).
QUEUE_FULL = "QUEUE_FULL"
CALL_TIMEOUT = "CALL_TIMEOUT"


class CallGovernor:
    """The queue that fronts the child session.

    Args:
        max_queue: the depth bound; a call arriving past it is refused with
            ``QUEUE_FULL``.
        min_interval_s: the pacing knob — the smallest gap between the starts
            of two serialized calls (the deploy config's
            ``GLOBAL_LAW_MIN_INTERVAL_S``).
        timeout_s: the per-call budget; it must cover the upstream's own caps
            (``GLOBAL_LAW_TIMEOUT_S`` defaults above ``UPSTREAM_CALL_CAP_S``).
    """

    def __init__(
        self,
        *,
        max_queue: int = 64,
        min_interval_s: float = 0.0,
        timeout_s: float = 100.0,
    ):
        if max_queue < 1:
            raise ValueError("the queue depth bound must be at least 1")
        self.max_queue = max_queue
        self.min_interval_s = min_interval_s
        self.timeout_s = timeout_s
        self._turn = threading.Lock()
        self._waiting = 0
        self._waiting_lock = threading.Lock()
        self._last_start = 0.0

    @classmethod
    def from_config(cls, config: ChildConfig) -> CallGovernor:
        return cls(
            max_queue=config.max_queue,
            min_interval_s=config.min_interval_s,
            timeout_s=config.timeout_s,
        )

    def run(
        self, session: ChildSession, name: str, arguments: dict[str, Any]
    ) -> Any:
        """One serialized call; the child's answer passes through unedited.

        Raises:
            RefusalError: ``QUEUE_FULL`` past the depth bound, ``CALL_TIMEOUT``
                when the child does not answer within the per-call budget. Both
                are honest refusals the served surface carries with the
                connector's stable code.
        """
        with self._waiting_lock:
            if self._waiting >= self.max_queue:
                raise RefusalError(
                    QUEUE_FULL,
                    f"the call queue is at its depth bound ({self.max_queue}); "
                    "the call was refused, not dropped — retry",
                )
            self._waiting += 1
        try:
            with self._turn:
                self._pace()
                self._last_start = time.monotonic()
                try:
                    return session.call_tool(name, arguments, timeout_s=self.timeout_s)
                except TimeoutError as error:
                    raise RefusalError(
                        CALL_TIMEOUT,
                        f"the child did not answer within {self.timeout_s:g}s: {error}",
                    ) from None
        finally:
            with self._waiting_lock:
                self._waiting -= 1

    def _pace(self) -> None:
        if self.min_interval_s <= 0:
            return
        wait = self.min_interval_s - (time.monotonic() - self._last_start)
        if wait > 0:
            time.sleep(wait)


def governor_timeout_satisfies_upstream_cap(timeout_s: float) -> bool:
    """Whether a per-call budget covers the upstream's own caps (R005)."""
    return timeout_s >= UPSTREAM_CALL_CAP_S
