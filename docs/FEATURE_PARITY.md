# Janus world interfaces

See the [interface contract](INTERFACES.md) for setup, session expiry and
recovery. The [Bridge console](../web/index.html) opens a local session.
[CLI clients](../hapa_janus_world_node/cli.py) use bearer authorization.
Opening the console does not submit an event. Both the diagnostic command
and the snapshot action write to the configured world. If an outcome is
uncertain, check the log before submitting another command.

| Capability | API | CLI | UI | Data source | Auth | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Liveness | GET /health | health | Health indicator | Clock and latest event | Public | HTTP test | Implemented |
| Access | POST /ui/session | No command | Automatic on load | Process memory | Local origin and intent | HTTP and JS tests | Local launcher only |
| Discovery | GET /capabilities | capabilities | GET /ui/capabilities | Node metadata | Bearer or browser session on UI route | HTTP test | Implemented |
| Command | POST /v1/world/commands | command | POST /ui/world/commands | Event log | Bearer or browser session on UI route | Temporary event and replay | Explicit write |
| Events | GET /v1/world/events | events | GET /ui/world/events | Ordered SQLite events | Bearer or browser session on UI route | Shared sequence readback | Implemented |
| State | GET /v1/world/state | state | GET /ui/world/state | Event projection and node context | Bearer or browser session on UI route | Temporary state readback | Implemented |
| Node context | POST /v1/world/node-snapshots | push-snapshot | POST /ui/world/node-snapshots | SQLite node snapshots and event log | Bearer or browser session on UI route | Temporary round trip | Explicit write |
| Diagnostics | Health, discovery and world routes | self-test | Check health and send command | Live world log | Bearer or browser session on UI route | Mocked and temporary checks | Both paths write real events |
| Process management | No route | start, stop, status | No control | CLI runtime record | Local process access | Mocked startup | CLI only |
