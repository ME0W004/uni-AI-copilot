# ADR 0001: Adoption of Modular Monolith Architecture

## Status
**Accepted** (2026-10-30)

## Context
We are designing the **University Knowledge Assistant**, a production-oriented RAG system for university institutional documentation. At the outset of this initiative, architectural decisions must balance:
- Rapid development velocity and developer ergonomics.
- System testability and local reproducibility.
- Clear separation of concerns across ingestion, indexing, retrieval, and generation.
- Long-term extensibility toward a multi-tenant university AI platform.

A common pitfall in modern AI engineering is premature decomposition into microservices (e.g., separate ingestion microservices, embedding services, vector search services, API gateways) before domain boundaries and traffic profiles have stabilized. This introduces heavy operational overhead, distributed transaction complexity, network serialization latency, and complex deployment requirements.

Conversely, an undisciplined single-file monolith risks tight coupling, spaghetti code, and vendor lock-in.

## Decision
We adopt a **Modular Monolith** pattern following Clean Architecture principles within a single Python repository:

1. **Clear Directory Boundaries**: Subsystems (`api/`, `core/`, `domain/`, `ingestion/`, `indexing/`, `retrieval/`, `generation/`, `storage/`, `evaluation/`) represent distinct modules with explicit responsibilities.
2. **Inward Dependency Flow**: Outer layers (API transport, external database drivers) depend on inner layers (domain models and interfaces). Domain entities have zero dependencies on web frameworks or third-party AI SDKs.
3. **Pluggable Abstractions**: External dependencies (LLMs, embedding providers, vector stores, relational databases) are accessed exclusively through abstract interfaces.
4. **Unified In-Process Execution**: During early phases, services interact via in-memory Python function and coroutine calls rather than distributed network RPCs.

## Alternatives Considered

### Alternative A: Distributed Microservices Architecture
- **Pros**: Independent deployability of compute-heavy ingestion vs low-latency retrieval.
- **Cons**: High operational overhead, complex local setup (Docker Compose, networking, message brokers), slower early iteration, and distributed tracing complexity.
- **Verdict**: Rejected as premature optimization.

### Alternative B: Ad-Hoc Scripting / Notebook-Based Architecture
- **Pros**: Fast initial prototyping.
- **Cons**: Poor testability, no formal contracts, severe code rot, impossible to maintain in production.
- **Verdict**: Rejected as incompatible with production quality standards.

## Consequences

### Positive
- **Simplicity**: Developers can run the entire backend and test suite locally with a single command (`uv run uvicorn ...` / `uv run pytest`).
- **High Cohesion & Low Coupling**: Clear module boundaries enforce separation of concerns while keeping refactoring friction low.
- **Zero Network Latency**: In-process calls eliminate inter-service serialization and network hops.
- **Future Decomposition Path**: If specific subsystems (e.g. GPU-heavy document ingestion) require independent horizontal scaling later, their clean interface boundaries make extracting them into separate microservices straightforward.

### Negative / Trade-offs
- **Single Process Scaling**: Compute-heavy operations (e.g. parsing 500-page PDFs) could impact the API event loop if not properly dispatched to background threads or processes.
- **Shared Deployment**: Updating one module requires redeploying the monolith application artifact.

## References
- Clean Architecture (Robert C. Martin)
- ADR Guidelines (Michael Nygard format)
