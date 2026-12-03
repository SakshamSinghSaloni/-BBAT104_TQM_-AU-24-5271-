"""
Lightweight in-memory sliding-window rate limiter for Auth, PIN Join, and CBT Autosave endpoints (NFR-12).
"""

from __future__ import annotations

from collections import defaultdict, deque
import os
import re
import threading
import time
from typing import Deque, Dict, Optional, Tuple


_JOIN_RE = re.compile(r"^/api/sessions/[^/]+/join$")
_CBT_WRITE_RE = re.compile(r"^/api/cbt/sessions/[^/]+/(response|telemetry)$")
_AUTH_PATHS = frozenset({
    "/api/auth/login",
    "/api/auth/register",
    "/auth/login",
    "/auth/register",
    "/api/institutions/register",
    "/auth/register-institution",
})


class SlidingWindowRateLimiter:
    """Thread-safe fixed-window / sliding-window rate limiter keyed by (bucket, client_ip)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._hits: Dict[Tuple[str, str], Deque[float]] = defaultdict(deque)
        is_prod = os.getenv("QUIZZUP_ENV", "development").strip().lower() == "production"
        self.auth_limit_per_min = int(os.getenv("QUIZZUP_RATE_LIMIT_AUTH", "30" if is_prod else "500"))
        self.join_limit_per_min = int(os.getenv("QUIZZUP_RATE_LIMIT_JOIN", "60" if is_prod else "500"))
        self.cbt_limit_per_min = int(os.getenv("QUIZZUP_RATE_LIMIT_CBT", "240" if is_prod else "1000"))

    def reset(self) -> None:
        """Clear accumulated request timestamps (for isolated tests)."""
        with self._lock:
            self._hits.clear()

    def classify_request(self, method: str, path: str) -> Optional[Tuple[str, int]]:
        """Map request method+path to (bucket_name, max_requests_per_min) or None if exempt."""
        m = method.upper()
        if path in _AUTH_PATHS and m == "POST":
            return ("auth", self.auth_limit_per_min)
        if (path == "/join" or _JOIN_RE.match(path)) and m == "POST":
            return ("join", self.join_limit_per_min)
        if _CBT_WRITE_RE.match(path) and m in ("PUT", "POST"):
            return ("cbt_write", self.cbt_limit_per_min)
        return None

    def is_allowed(
        self,
        *,
        bucket: str,
        client_id: str,
        limit: int,
        window_seconds: float = 60.0,
        now: Optional[float] = None,
    ) -> bool:
        """Return True if under quota and record timestamp; False when limit exceeded."""
        if limit <= 0:
            return True
        ts = now if now is not None else time.monotonic()
        cutoff = ts - window_seconds
        key = (bucket, client_id)
        with self._lock:
            dq = self._hits[key]
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= limit:
                return False
            dq.append(ts)
            return True


app_rate_limiter = SlidingWindowRateLimiter()
