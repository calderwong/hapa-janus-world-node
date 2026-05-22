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

No README screenshot has been captured yet for this source workspace. If a UI is promoted as canonical, store screenshots under `docs/assets/screenshots/` and embed them here.

## License

MIT License under Hapa.ai / Calder Wong. See `LICENSE`.

<!-- HAPA-README-SCREENSHOT-2026-05-22 -->

## Screenshot

![hapa-janus-world-node UI screenshot](docs/assets/screenshots/readme-hapa-janus-world-node.png)

Janus Bridge Console event tape/state/admin UI.
