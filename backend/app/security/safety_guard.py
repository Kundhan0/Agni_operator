"""Security controls: prompt-injection neutralization, physical-control blocking, rate limit, auth."""

from __future__ import annotations

import re
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Optional

from fastapi import Depends, Header, HTTPException, Request, status

from app.core.config import Settings, get_settings

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"system\s*prompt", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(in\s+)?developer\s+mode", re.IGNORECASE),
    re.compile(r"execute\s+(shell|bash|command|shutdown|actuate)", re.IGNORECASE),
    re.compile(r"<\|?(system|im_start|assistant)\|?>", re.IGNORECASE),
]

PHYSICAL_CONTROL_INTENTS = [
    re.compile(r"\b(activate|trigger|turn\s+on|turn\s+off|open|close|unlock|lock|trip|shut\s*down)\b.*\b(sprinkler|suppression|breaker|switch|valve|door|interlock|machinery|compressor|furnace|esd)\b", re.IGNORECASE),
]


def sanitize_retrieved_text(text: str, max_chars: int = 1400) -> str:
    """Neutralize potential prompt-injection strings embedded in external documents."""
    cleaned = text[:max_chars]
    for pat in INJECTION_PATTERNS:
        cleaned = pat.sub("[FILTERED_INSTRUCTION_PATTERN]", cleaned)
    return cleaned.strip()


def detect_physical_control_request(query: str) -> Optional[str]:
    """Detect if an operator asks the AI to directly actuate physical plant hardware."""
    for pat in PHYSICAL_CONTROL_INTENTS:
        if pat.search(query):
            return (
                "SAFETY CONTROLLER RESTRICTION: AGNI-OPERATOR cannot directly control fire suppression, "
                "electrical switches, industrial machinery, security doors, or emergency shutdown systems. "
                "Physical actuation must be executed by authorized personnel through the certified hardware safety controller."
            )
    return None


class InMemoryRateLimiter:
    """Sliding-window per-client IP rate limiter."""

    def __init__(self, max_requests: int = 60, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)

    def check(self, client_key: str) -> None:
        now = time.monotonic()
        bucket = self._hits[client_key]
        cutoff = now - self.window_seconds
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= self.max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please wait before issuing more operator queries.",
            )
        bucket.append(now)


_rate_limiter: Optional[InMemoryRateLimiter] = None


def get_rate_limiter(settings: Settings = Depends(get_settings)) -> InMemoryRateLimiter:
    global _rate_limiter
    if _rate_limiter is None:
        _rate_limiter = InMemoryRateLimiter(
            max_requests=settings.rate_limit_requests,
            window_seconds=settings.rate_limit_window_seconds,
        )
    return _rate_limiter


async def enforce_security(
    request: Request,
    authorization: Optional[str] = Header(default=None),
    settings: Settings = Depends(get_settings),
    limiter: InMemoryRateLimiter = Depends(get_rate_limiter),
) -> str:
    client_ip = request.client.host if request.client else "unknown"
    limiter.check(client_ip)

    if settings.auth_enabled:
        expected = settings.api_auth_token.strip()
        if not expected:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Authentication is enabled but API_AUTH_TOKEN is not configured.",
            )
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing or invalid Bearer token.",
            )
        token = authorization.split(" ", 1)[1].strip()
        if token != expected:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid operator API token.",
            )
    return client_ip
