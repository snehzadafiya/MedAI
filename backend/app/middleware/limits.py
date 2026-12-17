from collections import defaultdict, deque
from time import monotonic

from starlette.datastructures import Headers
from starlette.responses import JSONResponse

from app.core.config import settings as cfg


class Limits:
    """In-process sliding window for a single API replica."""

    def __init__(self, app):
        self.app = app
        self.requests = defaultdict(deque)
        self.next_gc = 0

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = Headers(scope=scope)
        path = scope["path"]

        async def fail(code, detail):
            await JSONResponse({"detail": detail}, status_code=code)(
                scope, receive, send
            )

        if scope["method"] in ("POST", "PATCH", "PUT"):
            limit = (
                cfg.max_upload_size_mb * 1024**2 + 65536
                if path.endswith("/documents/upload")
                else 65536
            )
            if not headers.get("content-length", "").isdigit():
                return await fail(411, "Content length required")
            if int(headers["content-length"]) > limit:
                return await fail(413, "Request too large")
        # The single-service deployment also serves the SPA and its assets.
        if (
            path.startswith("/api/")
            and path not in ("/api/v1/health", "/api/v1/ready")
            and scope["method"] != "OPTIONS"
        ):
            now = monotonic()
            if now > self.next_gc:
                for key in list(self.requests):
                    if self.requests[key][-1] <= now - 60:
                        del self.requests[key]
                self.next_gc = now + 60
            sensitive = path.endswith(
                ("/auth/login", "/auth/register", "/users/change-password")
            )
            key = ((scope.get("client") or ("unknown",))[0], sensitive)
            bucket = self.requests[key]
            while bucket and bucket[0] <= now - 60:
                bucket.popleft()
            if len(bucket) >= (
                min(cfg.rate_limit, 12) if sensitive else cfg.rate_limit
            ):
                return await fail(429, "Too many requests. Try again in one minute.")
            bucket.append(now)

        started = False

        async def private(message):
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
                message["headers"].extend(
                    [
                        (b"cache-control", b"no-store"),
                        (b"x-content-type-options", b"nosniff"),
                    ]
                )
            await send(message)

        try:
            await self.app(scope, receive, private)
        except Exception:
            # Avoid exception repr, SQL parameters and request contents in server logs.
            if not started:
                await fail(500, "Unable to complete request")
