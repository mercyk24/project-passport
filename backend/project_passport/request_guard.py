"""Stops other websites in the same browser from using the local API."""

from collections.abc import Awaitable, Callable, MutableMapping
from typing import Any
from urllib.parse import urlsplit

from starlette.responses import JSONResponse

Message = MutableMapping[str, Any]
MAX_BODY = 3 * 1024 * 1024
HEADERS = [
    (
        b"content-security-policy",
        b"default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; object-src 'none'; "
        b"base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
    ),
    (b"x-content-type-options", b"nosniff"),
    (b"referrer-policy", b"no-referrer"),
    (b"cross-origin-resource-policy", b"same-origin"),
    (b"cross-origin-opener-policy", b"same-origin"),
]


def _host_name(value: str) -> str:
    try:
        return (urlsplit(f"//{value}").hostname or "").lower()
    except ValueError:
        return ""


class RequestGuard:
    def __init__(self, app: Callable[..., Awaitable[None]], allowed_hosts: frozenset[str]) -> None:
        self.app = app
        self.allowed_hosts = allowed_hosts

    def _problem(self, path: str, headers: dict[str, str]) -> tuple[str, int] | None:
        host = headers.get("host", "")
        if _host_name(host) not in self.allowed_hosts:  # DNS rebinding
            return "host_not_allowed", 403
        if path.startswith("/api"):
            origin = headers.get("origin")
            if origin is not None and origin.partition("://")[2].lower() != host.lower():
                return "cross_site_request", 403
            if headers.get("sec-fetch-site", "none") not in ("same-origin", "none"):
                return "cross_site_request", 403
            length = headers.get("content-length", "0")
            if not length.isdigit() or int(length) > MAX_BODY:
                return "request_too_large", 413
        return None

    async def __call__(self, scope: Message, receive: Any, send: Any) -> None:
        if scope["type"] != "http":
            if scope["type"] == "lifespan":
                await self.app(scope, receive, send)
            return

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                extra = list(HEADERS)
                if scope["path"].startswith("/api"):
                    extra.append((b"cache-control", b"no-store"))
                message["headers"] = [*message.get("headers", []), *extra]
            await send(message)

        headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope["headers"]}
        if problem := self._problem(scope["path"], headers):
            code, status = problem
            await JSONResponse({"error": {"code": code, "params": {}}}, status)(
                scope, receive, send_with_headers
            )
            return
        await self.app(scope, receive, send_with_headers)
