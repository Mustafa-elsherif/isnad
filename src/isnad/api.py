"""HTTP API and web page, closed by default and small enough to audit."""

from __future__ import annotations

import hmac
import json
import logging
import os
import secrets
import time
from collections import OrderedDict, deque
from importlib import resources

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.middleware import Middleware
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, Response
from starlette.routing import Route

from .agent import Agent
from .engine import Engine
from .guard import InvalidQuestion

log = logging.getLogger("isnad.api")
MAX_BODY = 8_192


class RateLimiter:
    """Sliding window per client, with a cap on how many clients are remembered."""

    def __init__(self, limit: int, window: float = 60.0, clients: int = 10_000) -> None:
        self.limit, self.window, self.clients = limit, window, clients
        self._seen: OrderedDict[str, deque[float]] = OrderedDict()

    def allow(self, client: str, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        times = self._seen.setdefault(client, deque())
        self._seen.move_to_end(client)
        while len(self._seen) > self.clients:
            self._seen.popitem(last=False)
        while times and now - times[0] >= self.window:
            times.popleft()
        if len(times) >= self.limit:
            return False
        times.append(now)
        return True


class SecurityHeaders:
    """Pure ASGI middleware, so headers are also set on error responses."""

    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        nonce = secrets.token_urlsafe(16)
        scope.setdefault("state", {})["nonce"] = nonce
        policy = (
            f"default-src 'none'; script-src 'nonce-{nonce}'; style-src 'nonce-{nonce}'; "
            "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
        )
        extra = [
            (b"content-security-policy", policy.encode()),
            (b"x-content-type-options", b"nosniff"),
            (b"referrer-policy", b"no-referrer"),
            (b"cache-control", b"no-store"),
        ]

        async def send_with_headers(message) -> None:
            if message["type"] == "http.response.start":
                message["headers"] = [*message.get("headers", []), *extra]
            await send(message)

        await self.app(scope, receive, send_with_headers)


async def _read_body(request: Request) -> bytes | None:
    body = b""
    async for part in request.stream():
        body += part
        if len(body) > MAX_BODY:
            return None
    return body


def _error(message: str, status: int) -> JSONResponse:
    return JSONResponse({"error": message}, status_code=status)


def create_app(engine: Engine, api_key: str | None = None, per_minute: int = 60) -> Starlette:
    limiter = RateLimiter(per_minute)
    page = (resources.files("isnad") / "page.html").read_text(encoding="utf-8")

    async def home(request: Request) -> Response:
        return HTMLResponse(page.replace("__NONCE__", request.state.nonce))

    async def health(request: Request) -> Response:
        return JSONResponse({"status": "ok", "passages": len(engine.retriever.passages)})

    async def ask(request: Request) -> Response:
        # The proxy address is used on purpose: forwarded headers can be forged.
        client = request.client.host if request.client else "unknown"
        if not limiter.allow(client):
            return _error("too many requests", 429)
        if api_key:
            given = request.headers.get("authorization", "").removeprefix("Bearer ")
            if not hmac.compare_digest(given.encode(), api_key.encode()):
                return _error("a valid key is required", 401)
        if request.headers.get("content-type", "").split(";")[0] != "application/json":
            return _error("send application/json", 415)
        body = await _read_body(request)
        if body is None:
            return _error("the request is too large", 413)
        try:
            payload = json.loads(body)
        except (ValueError, RecursionError):
            return _error("the body is not valid JSON", 400)
        question = payload.get("question") if isinstance(payload, dict) else None
        try:
            result = await run_in_threadpool(Agent(engine).run, question)
        except InvalidQuestion as exc:
            return _error(str(exc), 422)
        except Exception:
            log.exception("question failed")  # The question itself is not logged.
            return _error("internal error", 500)
        return JSONResponse(result.to_dict())

    return Starlette(
        routes=[
            Route("/", home),
            Route("/health", health),
            Route("/api/ask", ask, methods=["POST"]),
        ],
        middleware=[Middleware(SecurityHeaders)],
    )


def key_for(host: str) -> str | None:
    """The configured key; serving beyond this machine without one is refused."""
    key = os.getenv("ISNAD_API_KEY") or None
    if key is None and host not in {"127.0.0.1", "localhost", "::1"}:
        raise SystemExit("set ISNAD_API_KEY before listening on a public address")
    if key is not None and len(key) < 24:
        raise SystemExit("ISNAD_API_KEY must have at least 24 characters")
    return key
