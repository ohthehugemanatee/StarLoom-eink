# 0003: Star data comes from Home Assistant

Status: accepted, 2026-12-31

Supersedes: 0001, only the decisions on the data source and on what the end-to-end harness runs.

## Context

The family moved its stars from StarLoom to ChoreOps, a Home Assistant integration. The panel kept showing the StarLoom totals.

## Decision

- The renderer reads each child's balance and ledger from the Home Assistant REST API with a long-lived token.
- The children's names are configuration. They select the entities to read.
- The end-to-end harness runs a pinned Home Assistant and sets the entities as plain states.

Home Assistant pushing the totals was rejected because the renderer would need storage to survive a restart. The panel drawing the page from Home Assistant data was rejected because it needs new firmware and a second layout.

## Consequences

- The cluster holds a Home Assistant token.
- The renderer depends on the entity names and on the ledger row format, which the harness does not check against ChoreOps. The live contract test does.
