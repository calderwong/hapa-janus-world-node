import pytest
from fastapi.testclient import TestClient

from hapa_janus_world_node.app import create_app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("HAPA_JANUS_WORLD_NODE_TOKEN", "test-token")
    monkeypatch.setenv("HAPA_JANUS_WORLD_NODE_STORAGE_DIR", str(tmp_path / "data"))

    monkeypatch.setenv("HAPA_JANUS_WORLD_NODE_DB_PATH", str(tmp_path / "data" / "test.sqlite3"))
    app = create_app()
    with TestClient(app) as c:
        yield c


def _auth_headers(token: str = "test-token"):
    return {"Authorization": f"Bearer {token}"}


def test_health_public(client: TestClient):
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data["ok"] is True
    assert data["service"] == "hapa-janus-world-node"
    assert data["api_version"] == "v1"


def test_ui_public(client: TestClient):
    r = client.get("/")
    assert r.status_code == 200
    assert "Hapa Janus World" in r.text


def test_capabilities_requires_auth(client: TestClient):
    r = client.get("/capabilities")
    assert r.status_code == 401

    r2 = client.get("/capabilities", headers=_auth_headers())
    assert r2.status_code == 200
    data = r2.json()
    assert data["service"] == "hapa-janus-world-node"
    assert data["api_version"] == "v1"


def test_append_command_and_read_events_and_state(client: TestClient):
    cmd = {"type": "context.layer.set", "data": {"layer": "test"}}

    r = client.post("/v1/world/commands", json=cmd)
    assert r.status_code == 401

    r2 = client.post("/v1/world/commands", json=cmd, headers=_auth_headers())
    assert r2.status_code == 200
    payload = r2.json()
    assert payload.get("ok") is True
    event = payload.get("event")
    assert isinstance(event, dict)
    assert event.get("type") == "context.layer.set"

    seq = int(event.get("seq") or 0)

    ev = client.get(f"/v1/world/events?since={max(0, seq - 1)}&limit=50", headers=_auth_headers())
    assert ev.status_code == 200
    ev_data = ev.json()
    assert ev_data.get("ok") is True
    events = ev_data.get("events")
    assert isinstance(events, list)
    assert any(e.get("seq") == seq for e in events if isinstance(e, dict))

    st = client.get("/v1/world/state", headers=_auth_headers())
    assert st.status_code == 200
    st_data = st.json()
    assert st_data.get("ok") is True
    state = st_data.get("state")
    assert isinstance(state, dict)
    ctx = state.get("context")
    assert isinstance(ctx, dict)
    layer = ctx.get("layer")
    assert isinstance(layer, dict)
    assert layer.get("layer") == "test"


def test_node_snapshot_roundtrip(client: TestClient):
    snap = {
        "node_id": "telemetry-node",
        "base_url": "http://127.0.0.1:8730",
        "ok": True,
        "capabilities": {"service": "telemetry-node"},
        "health": {"status": "healthy"},
    }

    r = client.post("/v1/world/node-snapshots", json=snap, headers=_auth_headers())
    assert r.status_code == 200
    data = r.json()
    assert data.get("ok") is True
    assert isinstance(data.get("snapshot"), dict)
    assert isinstance(data.get("event"), dict)
    assert data["event"].get("type") == "node.snapshot.updated"

    st = client.get("/v1/world/state", headers=_auth_headers())
    assert st.status_code == 200
    st_data = st.json()
    node_snaps = st_data.get("node_snapshots")
    assert isinstance(node_snaps, dict)
    assert "telemetry-node" in node_snaps
