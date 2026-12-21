# Phase 2 — Skill Registry

## Responsibilities

The Registry owns Skill identity, searchable metadata, immutable versions, lifecycle state, and dependency declarations. It does not execute Skills, call an LLM, or invoke MCP tools.

## Progressive disclosure

1. Catalog: list only PUBLISHED Skill summaries and lightweight metadata.
2. Retrieval: filter the catalog by domain and terms; hybrid ranking is a later increment.
3. Loading: fetch the current published version and its instruction body only when selected.
4. Dependency expansion: resolve declared dependencies and reject cycles before runtime loading.

## Lifecycle

- DRAFT: newly registered or edited version, not visible to normal catalog consumers.
- TESTING: reserved for validation workflows.
- PUBLISHED: selected immutable version is available to runtime consumers.
- DISABLED: Skill is temporarily unavailable.
- DEPRECATED: retained for history but not selected for new tasks.

Publishing a version updates the selected current version in one database transaction. Earlier published versions are marked DEPRECATED; version records remain available for history.

## API

- GET /api/v1/skills: published catalog; supports domain, keyword, limit, offset.
- GET /api/v1/skills/{skill_key}: loads a published Skill definition and dependency metadata.
- POST /api/v1/skills: create Skill and initial DRAFT version.
- POST /api/v1/skills/{skill_key}/versions: create a new DRAFT version.
- POST /api/v1/skills/{skill_key}/publish?version=N: publish a version.
- PUT /api/v1/skills/{skill_key}/dependencies: replace dependency declarations.

Write APIs require X-Registry-Admin-Token. Configure the secret through the environment; when absent, write APIs fail closed.

## Data ownership

- skill_definition: stable logical identity and catalog metadata.
- skill_version: immutable content and JSON schemas per version.
- skill_dependency: directed dependency edges.
- MCP tool mappings remain separate and are introduced with Tool Registry.

## Search evolution

The initial catalog endpoint uses metadata and PostgreSQL text matching. The next retrieval increment adds PostgreSQL full-text ranking, pgvector embeddings, Reciprocal Rank Fusion, and an optional reranker. Authorization, tenant, publication status, and domain constraints remain hard filters and cannot be overridden by semantic similarity.
