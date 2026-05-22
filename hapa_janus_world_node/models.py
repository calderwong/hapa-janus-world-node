from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class Actor(BaseModel):
    kind: Optional[str] = None
    id: Optional[str] = None

    model_config = ConfigDict(extra="allow")


class WorldCommand(BaseModel):
    command_id: Optional[str] = None
    ts: Optional[int] = None
    actor: Optional[Actor] = None
    type: str
    data: dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(extra="allow")


class NodeSnapshotIn(BaseModel):
    node_id: str
    base_url: Optional[str] = None
    capabilities: Optional[Any] = None
    health: Optional[Any] = None
    ok: Optional[bool] = None
    error: Optional[Any] = None

    model_config = ConfigDict(extra="allow")
