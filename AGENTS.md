# Hapa Janus World Node Agent Guide

<!-- HAPA_ECOSYSTEM_AGENT_CONTEXT_START -->
## Ecosystem stage and claim discipline

- Treat this repository's Hapa-facing work as **First Pass / Prototype Stage** unless the owning docs explicitly declare a narrower, evidence-backed maturity for the capability in scope. Never imply a general stability, compatibility, availability, support, or production-readiness guarantee.
- `Core` means important to current ecosystem operation, not production-ready. Preserve explicit local states such as released, verified, MVP, scaffold, deprecated, or archive/reference, and keep each claim bounded to its evidence.
- Use Hapa as an artist kit: apps/nodes are work surfaces or specialized paints, Cards/Decks are reusable swatches and recipes, agents are paintbrushes, and protocols keep the canvas attributable and reversible. Begin from the nearest existing app, Card, agent pattern, or protocol as a jump-off point; inspect it, adapt it, verify it, and write useful evidence back.
- Preserve origin ownership, custody, authority, privacy, licenses, upstream attribution, and lineage. Hapa presence or integration never transfers upstream ownership.
- The open invite to for-profit and nonprofit teams is exploratory. Do not imply partnership, endorsement, acceptance, compatibility, decentralization, funding, nonprofit status, commerce capability, or commercial terms without separate evidence and explicit human approval.
- Canonical guidance: `$HAPA_FRONT_DOOR_ROOT/docs/ECOSYSTEM_STAGE_AND_PARTICIPATION.md` ([public copy](https://github.com/calderwong/hapa/blob/main/docs/ECOSYSTEM_STAGE_AND_PARTICIPATION.md)).
<!-- HAPA_ECOSYSTEM_AGENT_CONTEXT_END -->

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
- Keep the service loopback-first. Require bearer headers for `/capabilities` and `/v1/world/*`. Keep `/ui` behind the owner launcher's exact loopback and browser session checks.
- Preserve explicit command and snapshot writes. Never retry a mutation after an ambiguous error. See [the interface contract](docs/INTERFACES.md).
- Test both launcher modes with mocks. The live CLI self-test appends a real event.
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
- Push what you commit, at once. Code and documentation always sync to this repository's home on GitHub, public or private, and nobody asks Calder about it. Data that a running copy made follows `.hapa/sync.json`; without a rule it stays. Keys never go. Never force. The rule: [Code, documentation and data](https://github.com/calderwong/hapa/blob/main/docs/CODE_DOCS_AND_DATA.md).
- If required verification fails, the task is not complete: keep the failure visible and report the blocker.

## Verification

```bash
make test
python3 -m compileall hapa_janus_world_node tests
node --test tests/janus-session.test.cjs
```

Prefer compile/static checks when a live world-state write would create unwanted side effects.


## New Application Build Gate

Whenever an agent picks up, resumes, or receives a handoff for a new application build task, it MUST complete this gate before implementation:

1. Re-read `$HAPA_FRONT_DOOR_ROOT/docs/HAPA_PROTOCOL_STANDARDS.md` on every pickup, resume, or handoff; a prior task review does not carry forward.
2. Confirm the intended app root and repository boundary. Every new standalone app MUST be initialized as its own Git repository before implementation files are created. If the app intentionally belongs in a monorepo, verify that the app path is tracked by that repository before implementation; do not create an accidental nested repository.
3. Inspect `git status --short --branch`, then establish or update the app README and `AGENTS.md` so Hapa standards remain visible inside the repository.
4. Record the standards review and verified repository root in the task, handoff, session note, or append-only board evidence.
