"""Bridge contract. In-process clients, temporary databases and mocked launchers only."""
import asyncio
import os
import secrets
from base64 import b64encode
from hashlib import sha256
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient

from hapa_janus_world_node import browser, cli
from hapa_janus_world_node.app import create_bridge_app

ORIGIN = "http://127.0.0.1:8741"
INTENT = {"Origin": ORIGIN, "Sec-Fetch-Site": "same-origin", "X-Hapa-UI-Intent": "janus-bridge"}
COMMAND = {"type": "context.layer.set", "data": {"layer": "fixture"}, "command_id": "demo"}
SNAPSHOT = {"node_id": "test-node", "ok": True}


@pytest.fixture()
def bridge(tmp_path, monkeypatch):
    for key, value in {
        "HOST": "127.0.0.1", "PORT": "8741", "TOKEN": secrets.token_urlsafe(),
        "DB_PATH": str(tmp_path / "test.sqlite3"), "STORAGE_DIR": str(tmp_path),
        "TOKEN_FILE": str(tmp_path / ".unused"), "ALLOW_QUERY_TOKEN": "1",
    }.items():
        monkeypatch.setenv("HAPA_JANUS_WORLD_NODE_" + key, value)
    app = create_bridge_app()
    with TestClient(app, base_url=ORIGIN, client=("127.0.0.1", 12345)) as client:
        yield client


def start(client):
    issued = client.post("/ui/session", headers=INTENT)
    assert issued.status_code == 204 and issued.content == b""
    assert issued.headers["cache-control"] == "no-store"
    return issued


def test_local_session_without_readable_authority(bridge):
    issued = start(bridge)
    cookie = issued.headers["set-cookie"].lower()
    for flag in ("httponly", "samesite=strict", "max-age=1800", "path=/ui"):
        assert flag in cookie
    assert "domain=" not in cookie
    assert "set-cookie" not in start(bridge).headers
    for path in ("/", "/health", "/docs", "/redoc", "/bridge.js", "/janus-session.js", "/openapi.json"):
        result = bridge.get(path)
        assert result.status_code == 200
        assert not any(value in result.text for value in
                       (bridge.app.state.settings.token, bridge.cookies[browser.COOKIE]))
        assert "https://cdn." not in result.text
        if path == "/":
            script = result.text.split("script data-hapa-kanban-ingress=")[1].split(">", 1)[1].split("</script>")[0]
            digest = b64encode(sha256(script.encode()).digest()).decode()
            assert "sha256-" + digest in result.headers["content-security-policy"]
        if path == "/" or path.endswith(".js"):
            for text in ("Authorization", "Bearer ", ".node_token", "document.cookie",
                         "localStorage.get", "localStorage.set", 'id="token"'):
                assert text not in result.text


def test_required_headers_for_session_command_and_snapshot(bridge):
    start(bridge)
    # Starlette TestClient would synthesize a missing Host header before dispatch.
    async def check_raw_requests():
        transport = httpx.ASGITransport(app=bridge.app, client=("127.0.0.1", 12345))
        async with httpx.AsyncClient(transport=transport, base_url=ORIGIN, cookies=bridge.cookies) as client:
            for key, bad in (("Host", "localhost:8741"), ("Host", "127.0.0.1:9123"),
                             ("Origin", "http://127.0.0.1:9123"), ("Origin", "null"),
                             ("Sec-Fetch-Site", "same-site"), ("X-Hapa-UI-Intent", "other")):
                for path, data in (("/ui/session", None), ("/ui/world/commands", COMMAND),
                                   ("/ui/world/node-snapshots", SNAPSHOT)):
                    for variation in ("missing", "wrong", "duplicate"):
                        req = client.build_request("POST", path, json=data, headers=INTENT)
                        if variation == "missing":
                            del req.headers[key]
                        elif variation == "wrong":
                            req.headers[key] = bad
                        else:
                            req.headers = type(req.headers)(req.headers.multi_items() + [(key, bad)])
                        result = await client.send(req)
                        assert result.status_code == 403, (key, path, variation)
                        assert "set-cookie" not in result.headers

    asyncio.run(check_raw_requests())
    assert bridge.get("/health").json()["latest_seq"] == 0
    assert bridge.post("/ui/session", headers=INTENT, content=b"{}").status_code == 400
    assert bridge.post("/ui/session?unexpected=1", headers=INTENT).status_code == 400
    headers = {**INTENT, "X-Forwarded-For": "127.0.0.1"}
    assert bridge.post("/ui/session", headers=headers).status_code == 403


def test_unknown_remote_and_wildcard_binds_fail_closed(bridge):
    for bind in [None, ("0.0.0.0", 8741), ("::", 8741), ("192.0.2.1", 8741),
                 ("localhost", 8741), ("127.0.0.1", 9999)]:
        bridge.app.state.janus_ui_bind = bind
        assert bridge.post("/ui/session", headers=INTENT).status_code == 403
    bridge.app.state.janus_ui_bind = ("127.0.0.1", 8741)
    remote = TestClient(bridge.app, base_url=ORIGIN, client=("192.0.2.1", 12345))
    assert remote.post("/ui/session", headers=INTENT).status_code == 403


def test_expiry_before_dispatch_and_shared_world_history(bridge):
    start(bridge)
    headers = {k: v for k, v in INTENT.items() if k != "Origin"}
    assert bridge.get("/ui/capabilities", headers=headers).status_code == 200
    before = browser.monotonic()
    with patch.object(browser, "monotonic", return_value=before + browser.TTL_SECONDS + 1):
        for kind, data in [("commands", COMMAND), ("node-snapshots", SNAPSHOT)]:
            result = bridge.post("/ui/world/" + kind, headers=INTENT, json=data)
            assert result.status_code == 401
            assert result.json()["detail"] == {"code": "janus_session_required", "phase": "pre_dispatch"}
        assert bridge.get("/health").json()["latest_seq"] == 0
        start(bridge)
        assert bridge.post("/ui/world/commands", headers=INTENT, json=COMMAND).status_code == 200
        assert bridge.post("/ui/world/node-snapshots", headers=INTENT, json=SNAPSHOT).status_code == 200
    events = bridge.get("/ui/world/events", headers=headers)
    assert events.headers["cache-control"] == "no-store"
    assert [e["seq"] for e in events.json()["events"]] == [1, 2]
    assert events.json()["events"][0]["data"]["command_id"] == "demo"
    state = bridge.get("/ui/world/state", headers=headers).json()
    assert state["state"]["context"]["layer"]["layer"] == "fixture"
    assert state["node_snapshots"]["test-node"]["ok"]
    auth = {"Authorization": "Bearer " + bridge.app.state.settings.token}
    assert bridge.get("/v1/world/events", headers=auth).json() == events.json()


def test_api_does_not_accept_browser_or_legacy_query_credentials(bridge):
    start(bridge)
    for path in ["/capabilities", "/v1/world/events", "/v1/world/state"]:
        assert bridge.get(path, headers=INTENT).status_code == 401
    for route, body in [("commands", COMMAND), ("node-snapshots", SNAPSHOT)]:
        assert bridge.post("/v1/world/" + route, headers=INTENT, json=body).status_code == 401
    # A disposable, synthetic marker only. Never put real authority into a URL.
    with patch.object(bridge.app.state, "settings", type("Fixture", (), {"token": "retired"})()):
        assert bridge.get("/capabilities", params={"token": "retired"}).status_code == 401
    assert bridge.get("/health").json()["latest_seq"] == 0


def test_launch_modes_bind_factory_without_starting_a_service(monkeypatch):
    monkeypatch.setattr(cli, "_load_runtime", lambda: None)
    with patch.dict(os.environ), patch("uvicorn.run") as run, patch.object(cli.subprocess, "Popen") as spawn, \
            patch.object(cli, "_save_runtime") as save:
        args = ["start", "--host", "127.0.0.1", "--port", "8877"]
        assert cli.main(args) == 0
        run.assert_called_once_with("hapa_janus_world_node.app:create_bridge_app", factory=True,
                                    host="127.0.0.1", port=8877, log_level="info", workers=1,
                                    proxy_headers=False, access_log=False)
        assert create_bridge_app().state.janus_ui_bind == ("127.0.0.1", 8877)
        assert cli.main(args + ["--daemon"]) == 0
        spawn.assert_called_once()
        assert spawn.call_args.args[0] == [
            cli.sys.executable, "-m", "uvicorn", "hapa_janus_world_node.app:create_bridge_app",
            "--factory", "--no-proxy-headers", "--no-access-log", "--workers", "1",
            "--host", "127.0.0.1", "--port", "8877",
        ]
        assert spawn.call_args.kwargs["env"]["HAPA_JANUS_WORLD_NODE_PORT"] == "8877"
        save.assert_called_once()
