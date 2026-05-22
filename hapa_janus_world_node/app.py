from __future__ import annotations

import datetime
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Request
from fastapi.responses import HTMLResponse

from .auth import verify_request_token
from .config import Settings, load_settings
from .database import WorldDB
from .models import NodeSnapshotIn, WorldCommand


def _utc_now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def _derive_state(events: list[dict[str, Any]]) -> dict[str, Any]:
    context: dict[str, Any] = {}
    ships: dict[str, Any] = {}
    camera_rigs: dict[str, Any] = {}
    cards: list[dict[str, Any]] = []
    resources: list[dict[str, Any]] = []
    ordnance: list[dict[str, Any]] = []
    formation: Any = None
    unhandled: list[dict[str, Any]] = []

    for e in events:
        et = str(e.get("type") or "")
        data = e.get("data") if isinstance(e.get("data"), dict) else {}

        if et == "context.layer.set":
            context["layer"] = data
        elif et == "formation.set":
            formation = data
        elif et == "node.upserted":
            node_id = data.get("node_id") or data.get("id")
            if isinstance(node_id, str) and node_id.strip():
                ships[node_id.strip()] = data
        elif et == "camera.rig.set":
            key = data.get("node_id") or data.get("ship_id") or data.get("rig_id")
            if isinstance(key, str) and key.strip():
                camera_rigs[key.strip()] = data
        elif et == "card.spawned":
            cards.append(data)
        elif et == "resource.minted":
            resources.append(data)
        elif et == "ordnance.crafted":
            ordnance.append(data)
        else:
            unhandled.append({"seq": e.get("seq"), "type": et})

    return {
        "context": context,
        "formation": formation,
        "ships": ships,
        "camera_rigs": camera_rigs,
        "cards": cards,
        "resources": resources,
        "ordnance": ordnance,
        "unhandled": unhandled,
    }


def create_app() -> FastAPI:
    load_dotenv(override=False)

    @asynccontextmanager
    async def _lifespan(app: FastAPI):
        settings = load_settings()
        app.state.settings = settings
        app.state.db = WorldDB(settings.db_path)

        if settings.token_is_generated:
            try:
                settings.token_file.parent.mkdir(parents=True, exist_ok=True)
                settings.token_file.write_text(settings.token, encoding="utf-8")
            except Exception:
                pass

        yield

    app = FastAPI(lifespan=_lifespan)

    def _require_auth(request: Request) -> None:
        settings: Settings = request.app.state.settings
        verify_request_token(request, settings.token, allow_query_token=settings.allow_query_token)

    @app.get("/", response_class=HTMLResponse)
    def get_index() -> HTMLResponse:
        ui_path = Path(__file__).parent.parent / "web" / "index.html"
        if ui_path.exists():
            return HTMLResponse(ui_path.read_text(encoding="utf-8"))
        return HTMLResponse("<h1>Hapa Janus World Node</h1>")

    @app.get("/health")
    def get_health(request: Request) -> dict[str, Any]:
        settings: Settings = request.app.state.settings
        db: WorldDB = request.app.state.db
        return {
            "ok": True,
            "service": settings.service_name,
            "api_version": settings.api_version,
            "time": _utc_now_iso(),
            "db_path": str(settings.db_path),
            "latest_seq": db.latest_seq(),
        }

    @app.get("/capabilities", dependencies=[Depends(_require_auth)])
    def get_capabilities(request: Request) -> dict[str, Any]:
        settings: Settings = request.app.state.settings
        return {
            "service": settings.service_name,
            "api_version": settings.api_version,
            "time": _utc_now_iso(),
            "auth": {"query_token": bool(settings.allow_query_token)},
            "features": {
                "world_events": True,
                "world_state": True,
                "node_snapshots": True,
            },
            "endpoints": {
                "health": "GET /health",
                "capabilities": "GET /capabilities",
                "commands": "POST /v1/world/commands",
                "events": "GET /v1/world/events",
                "state": "GET /v1/world/state",
                "node_snapshots": "POST /v1/world/node-snapshots",
            },
        }

    @app.post("/v1/world/commands", dependencies=[Depends(_require_auth)])
    def post_command(body: WorldCommand, request: Request) -> dict[str, Any]:
        db: WorldDB = request.app.state.db

        actor = body.actor.model_dump() if body.actor is not None else None
        data = dict(body.data or {})
        if body.command_id:
            data["command_id"] = body.command_id

        event = db.append_event(body.type, data=data, actor=actor, ts=body.ts)
        return {"ok": True, "event": event}

    @app.get("/v1/world/events", dependencies=[Depends(_require_auth)])
    def get_events(
        request: Request,
        since: int = 0,
        limit: int = 200,
    ) -> dict[str, Any]:
        db: WorldDB = request.app.state.db
        events = db.list_events(since=since, limit=limit)
        return {"ok": True, "latest_seq": db.latest_seq(), "events": events}

    @app.get("/v1/world/state", dependencies=[Depends(_require_auth)])
    def get_state(request: Request) -> dict[str, Any]:
        db: WorldDB = request.app.state.db
        events = db.list_all_events()
        state = _derive_state(events)
        return {
            "ok": True,
            "time": _utc_now_iso(),
            "latest_seq": db.latest_seq(),
            "counts": {"events": len(events)},
            "state": state,
            "node_snapshots": db.list_node_snapshots(),
        }

    @app.post("/v1/world/node-snapshots", dependencies=[Depends(_require_auth)])
    def post_node_snapshot(body: NodeSnapshotIn, request: Request) -> dict[str, Any]:
        db: WorldDB = request.app.state.db

        record = db.upsert_node_snapshot(
            node_id=body.node_id,
            base_url=body.base_url,
            capabilities=body.capabilities,
            health=body.health,
            ok=body.ok,
            error=body.error,
        )

        actor_header = request.headers.get("x-hapa-actor")
        actor = {"kind": "node", "id": (str(actor_header).strip() if actor_header else body.node_id)}

        evt = db.append_event(
            "node.snapshot.updated",
            data={"node_id": record.get("node_id"), "ok": record.get("ok"), "updated_ts": record.get("updated_ts")},
            actor=actor,
        )

        return {"ok": True, "snapshot": record, "event": evt}

    return app


app = create_app()
