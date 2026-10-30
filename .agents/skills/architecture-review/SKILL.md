---
name: architecture-review
description: >-
  Reviews proposed changes against Clean Architecture, module boundaries, coupling, maintainability,
  security boundaries, and scaling principles. Use before implementing major architectural changes,
  adding external services, or refactoring existing modules.
---

# Architecture Review & Governance Workflow

This skill provides a systematic rubric for reviewing design proposals and code changes against the architectural standards of the University Knowledge Assistant.

## 1. Core Architecture Tenets
- **Modular Monolith**: Single codebase with strict internal boundaries. Resists premature microservice decomposition.
- **Inward Dependency Rule**: Domain models (`domain/`) must never depend on API controllers, database drivers, or external AI APIs.
- **Interface Decoupling**: Storage, vector DBs, embeddings, and LLM completions must be encapsulated behind abstract protocols.
- **Stateless Services**: Retrieval and generation pipelines must remain stateless to support horizontal scaling.

## 2. Review Checklist

### A. Boundary & Coupling Audit
- [ ] Does any domain model import FastAPI, Pydantic Settings, SQLAlchemy, Qdrant, or external SDKs? (Must be NO).
- [ ] Are API endpoints thin controllers delegating work to application services?
- [ ] Are inter-module dependencies explicit and injected via constructors or FastAPI dependencies?

### B. Vendor Lock-in Assessment
- [ ] Can the LLM provider be swapped (e.g. from Gemini to an open-source model) by altering configuration alone?
- [ ] Can the vector database be swapped (e.g. from Qdrant to pgvector) without touching retrieval domain logic?

### C. Security & Governance Review
- [ ] Are secrets or credentials hardcoded anywhere in the diff?
- [ ] Does the change introduce unchecked prompt injection vectors?
- [ ] Are untrusted user inputs and document texts properly sanitized?

### D. Complexity & Overengineering Check
- [ ] Does this change introduce unnecessary frameworks (e.g. heavy agent frameworks, complex graph engines) where a simple class or function suffices?
- [ ] Is there an Architecture Decision Record (ADR) in `docs/architecture/adr/` if this introduces a new persistent store or major library?

## 3. Review Outcome Documentation
Record the findings in the PR or task review:
1. **Approval Status**: Approved, Approved with Conditions, or Request Changes.
2. **Identified Violations**: Specific file and line references violating architectural rules.
3. **Required Refactorings**: Concrete steps to bring code into compliance.
