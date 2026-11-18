> Current execution plan: tasks/plan.md. Stage 0 corrections in progress; source content approval pending. A and initial B acquisition exist; D–G acceptance gates have not passed.

# University Knowledge Assistant — Development Roadmap

This roadmap outlines the sequenced development milestones from initial architecture foundation to full institutional platform deployment.

---

## Milestone Matrix

```mermaid
flowchart LR
    A["Milestone A:\nEngineering Foundation\n(ACTIVE / DONE)"] --> B["Milestone B:\nAgent-Assisted Research"]
    B --> C["Milestone C:\nMissing Sources & Human Completion"]
    C --> D["Milestone D:\nDocument Ingestion & Persian Prep"]
    D --> E["Milestone E:\nHybrid Retrieval & RAG Engine"]
    E --> F["Milestone F:\nEvaluation & MVP Interface"]
    F --> G["Milestone G:\nEnterprise University Platform"]
```

---

## Milestone Breakdown

### Milestone A — Engineering Foundation & Agent Configuration
- **Status**: **Complete (Phase 01)**
- **Objectives**: Establish Clean Architecture repository structure, developer tooling, typed settings, operational FastAPI foundation, metadata contracts, Antigravity rules and skills, test harness, and CI.
- **Dependencies**: None.
- **Acceptance Criteria**:
  - [x] Repository structured with modular monolith layout.
  - [x] Dependencies resolve and install via `uv`.
  - [x] FastAPI application starts cleanly without external credentials.
  - [x] `GET /health` responds with structured status.
  - [x] Ruff, mypy, and pytest execute with zero errors.
  - [x] Operational contracts and JSON Schemas created.
  - [x] Antigravity rules and 5 custom skills authored.

---

### Milestone B — Agent-Assisted Source Research
- **Status**: **Initial acquisition complete; content currency and coverage not certified**
- **Prerequisite**: User provides authorized university target URL (e.g. `https://example.ac.ir`).
- **Objectives**: Execute development-time research protocol using `.agents/skills/source-research/SKILL.md` inside Antigravity. Inspect public pages section-by-section, download raw documents to `knowledge_base/raw/`, compute SHA-256 hashes, generate `SourceRecord` entries in `source_manifest.json`, and track progress.
- **Dependencies**: Milestone A complete.
- **Acceptance Criteria**:
  - [ ] Research conducted strictly within authorized domain scope.
  - [ ] Raw documents stored in `knowledge_base/raw/<category>/`.
  - [ ] Valid `source_manifest.json` populated with zero schema errors.
  - [ ] Missing, broken, or login-protected links documented in `missing_sources_report.json`.

---

### Milestone C — Missing Sources & Human Completion
- **Status**: **Active — selected educational source review**
- **Objectives**: Review anomalies logged in `missing_sources_report.json`. The human developer supplies missing circulars or downloads login-protected documents manually. Manifests are reconciled and audited via `dataset-audit`.
- **Dependencies**: Milestone B complete.
- **Acceptance Criteria**:
  - [ ] All high-severity missing documents resolved or explicitly waived.
  - [ ] `dataset-audit` runs with zero broken paths or hash mismatches.

---

### Milestone D — Document Ingestion & Persian Normalization
- **Status**: **Planned**
- **Objectives**: Implement parsing adapters for PDF (PyMuPDF), Word (python-docx), and HTML. Build Persian text normalization pipeline (ZWNJ handling, Arabic/Persian character normalization, diacritic stripping). Implement semantic section-aware chunking.
- **Dependencies**: Milestone C complete.
- **Acceptance Criteria**:
  - [ ] Multi-format parsing extracting clean text and tables.
  - [ ] Persian text normalized without character corruption.
  - [ ] Normalized documents saved in `knowledge_base/curated/` with `DocumentRecord` manifests.
  - [ ] Chunking preserves section hierarchy and heading metadata.

---

### Milestone E — Hybrid Retrieval & RAG Query Engine
- **Status**: **Planned**
- **Objectives**: Implement provider-decoupled embedding client, Qdrant vector indexing, sparse lexical BM25 index, hybrid Reciprocal Rank Fusion (RRF), cross-encoder reranker, prompt boundary defense, and citation verification.
- **Dependencies**: Milestone D complete.
- **Acceptance Criteria**:
  - [ ] Dual indexing pipeline (Qdrant + BM25) functional.
  - [ ] Hybrid retrieval queries return relevant chunks with confidence scores.
  - [ ] LLM answers generated with traceable `Citation` objects matching evidence.
  - [ ] Out-of-scope or unanswerable queries trigger graceful abstention.

---

### Milestone F — Evaluation Suite & MVP Interface
- **Status**: **Planned**
- **Objectives**: Build a 50+ question Persian benchmark dataset covering factual, procedural, and negative test cases. Measure Hit Rate@K, MRR, Faithfulness, Citation Precision, and Abstention Accuracy. Provide a minimal web chat interface or Streamlit dashboard for stakeholder demonstration.
- **Dependencies**: Milestone E complete.
- **Acceptance Criteria**:
  - [ ] Faithfulness score $> 90\%$ on benchmark dataset.
  - [ ] Citation precision $> 95\%$.
  - [ ] Zero unverified claims in gold evaluation set.
  - [ ] Working interactive demonstration UI connected to backend.

---

### Milestone G — Enterprise University Platform
- **Status**: **Long-Term Vision**
- **Objectives**: Integrate university Central Authentication Service (CAS / SSO), implement role-based access control (RBAC), multi-tenant department knowledge bases, chat history persistence, and containerized on-premise deployment.
- **Dependencies**: Milestone F complete.
- **Acceptance Criteria**:
  - [ ] Secure SSO login with student and faculty role scoping.
  - [ ] Restricted document collections accessible only to authorized roles.
  - [ ] Production-ready Docker containerization and Kubernetes Helm charts.
