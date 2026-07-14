# Hapa Janus World Node Agent Guide

## Node Role

`hapa-janus-world-node` is the local Janus world truth kernel. It records world events, derives world-state snapshots, ingests node snapshots, and exposes a FastAPI bridge console for world-state review.

## Source Of Truth

- `README.md` defines the repo role, setup, run, and Hapa ecosystem context.
- `hapa_janus_world_node/` owns the FastAPI app, event/state logic, auth/config, and local models.
- `web/index.html` is the Janus Bridge Console UI.
- `tests/` covers local behavior.
- `SECURITY.md` defines publication secret checks.

## Safe Edit Boundaries

- Treat world-state writes as authority-sensitive and keep write operations explicit.
- Keep the service loopback-first and token-gated for mutation routes.
- Do not commit `.node_token`, `.env`, SQLite event/state DBs, generated snapshots, logs, or private node state.
- Preserve event ordering, IDs, timestamps, provenance, and replayability when changing world-state logic.
- Significant canon/world-state promotions should leave evidence in Overwatch or the relevant Quest board.

## Hapa Connectivity

- Reads world commands, node snapshots, operator bridge input, and auth/config state.
- Produces append-only world events, derived state snapshots, bridge-console views, and API responses.
- Related nodes: `hapa-spaceship-desktop-hijack`, `hapa-space`, `hapa-telemetry-node`, `hapa-lore-node`, Hapa wiki, and Overwatch operations.
- Runtime DB snapshots belong in `hapa-vault`; source, docs, tests, and tiny fixtures belong in Git.

## Completion Commit Protocol

- A source or documentation task is not complete until its intended changes are verified and recorded in a focused commit.
- Before committing, inspect the worktree and staged diff, then stage only the files intended for the task.
- Never commit credentials, runtime databases, logs, generated media, build outputs, private payloads, or workstation-specific absolute paths.
- Use a focused commit message, preserve the repository's configured identity, and never rewrite global Git identity settings.
- A commit does not authorize a push, merge, deployment, or other external action; those require the task's explicit authority.
- If required verification fails, the task is not complete: keep the failure visible and report the blocker.

## Verification

```bash
make test
python3 -m compileall hapa_janus_world_node tests
```

Prefer compile/static checks when a live world-state write would create unwanted side effects.
