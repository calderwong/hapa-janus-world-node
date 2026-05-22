from __future__ import annotations

import json
from typing import Any, Optional


def _http_json(method: str, url: str, *, token: Optional[str], payload: Optional[dict[str, Any]]) -> dict[str, Any]:
    import urllib.error
    import urllib.request

    data = None
    headers: dict[str, str] = {}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url=url, method=method, data=data, headers=headers)

    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            body = res.read()
            return json.loads(body.decode("utf-8")) if body else {}
    except urllib.error.HTTPError as exc:
        body = exc.read() if hasattr(exc, "read") else b""
        text = body.decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code}: {text}")
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Node unavailable: {exc}")


def run_self_test(base_url: str, token: Optional[str]) -> dict[str, Any]:
    base_url = str(base_url or "").strip().rstrip("/")
    tok = str(token or "").strip() or None

    out: dict[str, Any] = {"ok": True, "base_url": base_url, "steps": []}

    def _step(name: str, fn):
        try:
            value = fn()
            out["steps"].append({"name": name, "ok": True, "value": value})
            return value
        except Exception as exc:
            out["ok"] = False
            out["steps"].append({"name": name, "ok": False, "error": str(exc)})
            return None

    _step("health", lambda: _http_json("GET", base_url + "/health", token=None, payload=None))

    if tok:
        _step("capabilities", lambda: _http_json("GET", base_url + "/capabilities", token=tok, payload=None))
    else:
        out["steps"].append({"name": "capabilities", "ok": False, "error": "missing token"})
        out["ok"] = False
        return out

    cmd = {"type": "context.layer.set", "data": {"layer": "self_test"}}
    cmd_res = _step("post_command", lambda: _http_json("POST", base_url + "/v1/world/commands", token=tok, payload=cmd))

    since = 0
    try:
        ev = (cmd_res or {}).get("event")
        if isinstance(ev, dict) and ev.get("seq") is not None:
            since = int(ev.get("seq") or 0) - 1
            if since < 0:
                since = 0
    except Exception:
        since = 0

    _step("events", lambda: _http_json("GET", base_url + f"/v1/world/events?since={since}&limit=50", token=tok, payload=None))
    _step("state", lambda: _http_json("GET", base_url + "/v1/world/state", token=tok, payload=None))

    return out
