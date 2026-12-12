# Janus World Node interface contract

Start the local owner with `python -m hapa_janus_world_node start` and visit
`http://127.0.0.1:8741/`. CLI names below follow `python -m hapa_janus_world_node`.
Use `--help` for arguments. See [README](../README.md) for setup.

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

## Access and recovery

The CLI uses a bearer from its environment or local token file. Both legacy
query-token settings are ignored. Browser cookies cannot authorize the
bearer routes. The owner launcher passes its exact bind to the app, disables
proxy trust and access URL logging, and uses a single worker. Generic ASGI
launches without the owner bind only serve the API and public shell.
The local machine is the trust boundary. Local software can imitate a browser.

The bridge sends an empty same-origin POST without a query. A loopback
listener and peer, exact Host and Origin, `Sec-Fetch-Site: same-origin` and
`X-Hapa-UI-Intent: janus-bridge` are required. Forwarded requests are refused.
Every UI route repeats the same checks. GET may omit Origin but must match if
present. A 204 response establishes or resumes an opaque host-only HttpOnly
SameSite Strict cookie scoped to /ui. Resume never extends its 30-minute
lifetime. Restart and eviction from the 64-session table also end a session.

A 401 with detail code `janus_session_required` and phase `pre_dispatch`
alone permits automatic renewal and one replay. Concurrent requests share
renewal. A second rejection, server error, or transport failure stops that
request without another attempt. Inspect event IDs, sequence and command
metadata before manually resubmitting an uncertain write. Command IDs are
metadata and do not guarantee deduplication.

Disconnect stops the three read timers and disables writes. Displayed
data may then be stale. Pause affects the event tape only. The source
keeps world event IDs, sequence, timestamps and actor data in the same
handlers for both interfaces.

## Documentation and verification

`/docs` and `/redoc` display this local contract and link to `/openapi.json`
without loading third-party scripts. Offline tests exercise synthetic HTTP
requests, mocked launcher arguments and simulated browser controls. Launch,
process cleanup and live visual acceptance are separate checks.
