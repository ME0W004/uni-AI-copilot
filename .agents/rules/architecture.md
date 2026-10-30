---
description: Enforce module boundaries, Clean Architecture principles, dependency direction, interface-driven external integrations, and ADR requirements.
trigger: model_decision
---

# Architecture Rules

## 1. Modular Monolith & Clean Boundaries
- The application follows Clean Architecture within a single maintainable repository.
- Avoid introducing microservices, complex distributed queues, or premature orchestrator frameworks.
- Respect directory package boundaries:
  - `core/`: Application settings, logging, shared baseline primitives. No business logic.
  - `domain/`: Pure schemas, business entities, and citation contracts. Zero dependency on web frameworks or concrete database drivers.
  - `api/`: REST endpoints, request/response transport mapping. Depends only on `domain` and service interfaces.
  - `ingestion/`, `indexing/`, `retrieval/`, `generation/`: Service domain packages that implement retrieval and indexing pipelines behind abstract interfaces.
  - `storage/`: Adapters for relational (SQLite/PostgreSQL) and vector (Qdrant) persistence.

## 2. Dependency Direction
- Dependencies must strictly flow inward:
  - External Frameworks/Drivers → Interface Adapters → Domain Entities
- High-level policy modules must never depend on low-level implementation details. Both must depend on abstractions.
- Never directly import concrete vector DB clients or third-party LLM libraries inside domain or API controllers.

## 3. Interfaces Over Vendor Lock-in
- Vector storage, LLM completion, and embedding generation must be encapsulated behind abstract base classes (Protocols or ABCs).
- Switching from Gemini to a local Ollama model or from SQLite to PostgreSQL must only require providing a new adapter class without rewriting domain logic.

## 4. Architectural Decision Records (ADRs)
- Any non-trivial architectural change, new external dependency, or storage engine modification requires an ADR in `docs/architecture/adr/`.
- ADRs must document: Context, Decision, Alternatives Considered, Consequences, and Status.
