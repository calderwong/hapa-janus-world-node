# Hapa Janus World Node

Local world truth kernel with a SQLite-backed event log, derived state snapshot, FastAPI service, tests, and browser bridge UI.

## Status

Source workspace normalized for local Hapa development on 2026-05-22.

## Setup

```bash
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
```

## Run

```bash
make dev or python -m hapa_janus_world_node.app
```

## Test / verification

```bash
make test
```

## Project structure

- Source, tests, scripts, and app files live in this repository root unless noted otherwise.
- Generated artifacts, databases, dependency folders, build outputs, and secrets are intentionally ignored by `.gitignore`.

## Screenshots

A README screenshot is embedded below. Keep screenshots under `docs/assets/screenshots/` and refresh them when the UI changes materially.

## License

MIT License under Hapa.ai / Calder Wong. See `LICENSE`.

<!-- HAPA-README-SCREENSHOT-2026-05-22 -->

## Screenshot

![hapa-janus-world-node UI screenshot](docs/assets/screenshots/readme-hapa-janus-world-node.png)

Janus Bridge Console event tape/state/admin UI.


<!-- HAPA-README-QUALITY-PASS-2026-05-22 -->

## Hapa ecosystem context

### Purpose

Local world truth kernel for Janus: append-only world events, derived state snapshots, command ingestion, and node snapshot ingest.

### Current status

- Status: **active world-state node**.
- Local source root: `/Users/calderwong/Desktop/hapa-janus-world-node`.
- This README is intended to be useful to both human operators and future agents: it should explain what the node is for, what it consumes, what it emits, how it connects to other Hapa nodes, and what should stay out of git.

### Inputs

- World commands, node snapshots, bearer token, event/state queries

### Outputs

- SQLite-backed event log, derived world state, bridge-console timeline, and API responses

### Interfaces

- FastAPI service
- SQLite event/state store
- Janus Bridge Console UI
- CLI/self-tests

### Related Hapa nodes

- [Hapa AG / Dev Proto](file:///Users/calderwong/Desktop/hapa-dev-proto) — Primary local-first app; many nodes feed it cards, assets, chat, debug, or projection data.
- [Hapa Worldbuilding Wiki](file:///Users/calderwong/Desktop/Hapa_Worldbuilding_Wiki) — Canonical Markdown graph for lore, nodes, names, cards, systems, and provenance.
- [Overwatch](file:///Users/calderwong/Desktop/.Overwatch) — Operations map: inventory, source index, task inbox, protocols, and runbooks.
- [Hapa Telemetry Node](file:///Users/calderwong/Desktop/hapa-telemetry-node) — Discovery/monitoring hub for node health, capabilities, launchers, and relationships.
- [Hapa Keys Node](file:///Users/calderwong/Desktop/hapa-keys-node) — Local key vault used by authenticated nodes and tools.
- [Hapa Lore Node](file:///Users/calderwong/Desktop/hapa-lore-node) — Chronicle/canon service for daily progress, lore, and searchable wisdom.
- [Hapa Anvil Node](file:///Users/calderwong/Desktop/hapa-anvil-node) — Card standardization/evaluation/forge node for turning raw card ideas into usable artifacts.
- [Hapa MLX Station](file:///Users/calderwong/hapa-mlx-station) — Apple Silicon media-generation station that produces visual/audio assets for cards, wiki, and production runs.
- [Hapa Lance Node](file:///Users/calderwong/Desktop/hapa-lance-node) — Local indexing/projection layer for cards, wiki chunks, embeddings, and multimodal records.

### Operating contract

- Treat generated media, local databases, model weights, dependency folders, build outputs, app bundles, and secrets as runtime artifacts unless this README explicitly says otherwise.
- Prefer loopback/local operation first; expose network services only with explicit auth and operator intent.
- When this node produces artifacts for another node, record enough provenance for the receiving node or wiki page to recover the source path, command, prompt, or API request.
- Keep `README.md`, `LICENSE`, `NOTICE.md` where applicable, and repo-local screenshots current as the node evolves.
