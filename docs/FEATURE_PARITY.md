# Janus world interfaces

Use the [Janus CLI](../hapa_janus_world_node/cli.py) through `python -m hapa_janus_world_node`. The [Bridge console](../web/index.html) and [HTTP service](../hapa_janus_world_node/app.py) operate on the configured world. The console expects a token. Automatic first-party sessions and live end-to-end equivalence remain unverified.

| Capability | API | CLI | UI | Data source | Auth | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Connect | `GET /health`, `GET /capabilities` | `health`, `capabilities` | Connect | Runtime and world configuration | Public health, bearer for capabilities | Check the same port and capability set in both responses. | partial |
| Follow changes | `GET /v1/world/events` | `events` | Tail or Pause | Ordered world event log | Bearer | Compare event sequences after the same cursor. Check limits before declaring a gap. | partial |
| Inspect current state | `GET /v1/world/state` | `state` | Refresh | State derived from events | Bearer | Compare the latest sequence and inspect unhandled events before relying on the snapshot. | partial |
| Write a world event | `POST /v1/world/commands` | `command` | Send Command | Operator input and event database | Explicit write authority and bearer | Use `make test` against fixtures. For a permitted write, compare its receipt to the event log. | partial |
| Share a node snapshot | `POST /v1/world/node-snapshots` | `push-snapshot` | Send Snapshot | Origin node and world log | Explicit write authority and bearer | Compare the submitted node ID and stored event. Do not resend an unknown outcome. | partial |
