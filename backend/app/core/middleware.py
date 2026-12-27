"""Rate limiting, request size limits and security headers."""

from __future__ import annotations

import time
from collections import defaultdict, deque

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.config import get_settings


class SlidingWindowLimiter:
    def __init__(self) -> None:
        self.hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str, limit: int, window: float = 60.0) -> bool:
        now = time.monotonic()
        bucket = self.hits[key]
        while bucket and now - bucket[0] > window:
            bucket.popleft()
        if len(bucket) >= limit:
            return False
        bucket.append(now)
        if len(self.hits) > 50_000:  # keep memory bounded
            self.hits.clear()
        return True


limiter = SlidingWindowLimiter()


def client_ip(request: Request, trusted_proxies: int = 0) -> str:
    """The caller's address for rate limiting.

    X-Forwarded-For is only read when the app sits behind trusted proxies (each
    one appends the address it saw), and then from the right, so a client can't
    pick its own address by sending the header itself.
    """
    direct = request.client.host if request.client else "unknown"
    if trusted_proxies <= 0:
        return direct
    hops = [h.strip() for h in request.headers.get("x-forwarded-for", "").split(",") if h.strip()]
    if len(hops) >= trusted_proxies:
        return hops[-trusted_proxies]
    return direct


class ProtectionMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        settings = get_settings()
        path = request.url.path

        length = request.headers.get("content-length")
        if length and length.isdigit() and int(length) > settings.max_request_bytes:
            return JSONResponse({"detail": "Request is too large"}, status_code=413)

        if path.startswith("/api/") and request.method != "OPTIONS":
            ip = client_ip(request, settings.trusted_proxy_count)
            if path.startswith("/api/v1/advisor"):
                if not limiter.allow(f"advisor:{ip}", settings.advisor_rate_limit_per_minute):
                    return JSONResponse(
                        {"detail": "Too many advisor questions. Please wait a minute."},
                        status_code=429,
                        headers={"Retry-After": "60"},
                    )
            if not limiter.allow(f"api:{ip}", settings.rate_limit_per_minute):
                return JSONResponse(
                    {"detail": "Too many requests. Please wait a minute."},
                    status_code=429,
                    headers={"Retry-After": "60"},
                )

        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        if settings.environment == "production":
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        return response
