# Hapa Janus World Node Interface Contract

The Janus World Node is loopback-first on `http://127.0.0.1:8741`. `GET /health` is its public liveness probe; `GET /capabilities` and state-changing operations require the local bearer token. The bridge console is served from the same service.

## CLI

Run `python3 -m hapa_janus_world_node --help`. Commands: `start`, `stop`, `status`, `health`, `capabilities`, `command`, `events`, `state`, `push-snapshot`, and `self-test`.

## API and UI

Discovery: `/health`, `/capabilities`; world commands, event reads, state reads, and snapshot ingest are exposed beneath `/v1/*`. Preserve event ordering, IDs, timestamps, provenance, and replayability. The Janus Bridge Console is the UI operator surface.

## Verification

Use `make test` and `python3 -m compileall hapa_janus_world_node tests`. Prefer static checks when live writes would create unwanted world-state records.
