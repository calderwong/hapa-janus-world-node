"""Local-only browser sessions. Bearer authentication stays in auth.py."""
import secrets
from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request, Response

COOKIE = "hapa_janus_session"
TTL_SECONDS = 30 * 60
MAX_SESSIONS = 64
LOOPBACK = {"127.0.0.1", "::1"}


def _origin(request: Request) -> str:
    # An accepted loopback connection alone cannot distinguish wildcard listeners.
    # Only the owner launcher supplies its actual bind. Unknown ASGI hosts fail shut.
    bind = getattr(request.app.state, "janus_ui_bind", None)
    server = request.scope.get("server")
    peer = request.client
    scheme = request.scope.get("scheme")
    denied = HTTPException(403, "Local Janus Bridge request required")
    if (not bind or bind[0] not in LOOPBACK or not server or tuple(server) != bind
            or not peer or peer.host not in LOOPBACK or scheme not in ("http", "https")):
        raise denied

    host, port = bind
    authority = f"[{host}]" if ":" in host else host
    if port != (443 if scheme == "https" else 80):
        authority += f":{port}"
    origin = f"{scheme}://{authority}"
    headers = request.headers
    if (headers.getlist("host") != [authority]
            or headers.getlist("sec-fetch-site") != ["same-origin"]
            or headers.getlist("x-hapa-ui-intent") != ["janus-bridge"]
            or any(key == "forwarded" or key.startswith("x-forwarded-") for key in headers)):
        raise denied
    # Same-origin GETs may omit Origin. A supplied Origin must always agree.
    if request.method != "GET" or "origin" in headers:
        if headers.getlist("origin") != [origin]:
            raise denied
    return origin


class BrowserSessions:
    def __init__(self):
        self._sessions = {}
        self._lock = Lock()

    async def start(self, request: Request):
        origin = _origin(request)
        if (request.scope["query_string"] or "transfer-encoding" in request.headers
                or request.headers.getlist("content-length") not in ([], ["0"])):
            raise HTTPException(400, "Empty session request required")
        async for chunk in request.stream():
            if chunk:
                raise HTTPException(400, "Empty session request required")

        sid = request.cookies.get(COOKIE)
        with self._lock:
            now = monotonic()
            self._sessions = {k: v for k, v in self._sessions.items() if v[1] > now}
            if sid in self._sessions and self._sessions[sid][0] == origin:
                # Resume without extending the original absolute lifetime.
                return Response(status_code=204, headers={"Cache-Control": "no-store"})
            if len(self._sessions) >= MAX_SESSIONS:
                self._sessions.pop(next(iter(self._sessions)))
            sid = secrets.token_urlsafe(32)
            self._sessions[sid] = (origin, now + TTL_SECONDS)
        response = Response(status_code=204, headers={"Cache-Control": "no-store"})
        response.set_cookie(COOKIE, sid, max_age=TTL_SECONDS, httponly=True,
                            secure=origin.startswith("https:"), samesite="strict", path="/ui")
        return response

    async def require(self, request: Request, response: Response):
        origin = _origin(request)
        with self._lock:
            session = self._sessions.get(request.cookies.get(COOKIE))
            if not session or session[0] != origin or session[1] <= monotonic():
                raise HTTPException(401, {"code": "janus_session_required", "phase": "pre_dispatch"},
                                    headers={"Cache-Control": "no-store"})
        response.headers["Cache-Control"] = "no-store"
