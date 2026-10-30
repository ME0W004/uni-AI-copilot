# System Architecture Overview

## 1. Problem Statement

Universities produce vast quantities of institutional documentation: academic regulations, educational bylaws, thesis defense guidelines, dormitory rules, scholarship notices, curriculum requirements, and official circulars.

For students, faculty, and administrative staff, navigating this documentation is notoriously challenging:
- Documents are distributed across disparate faculty portals, PDF circulars, and bulletin boards.
- Regulations are updated across semesters, leading to confusion over active vs superseded rules.
- Search capabilities on university websites are often basic keyword-based engines that cannot synthesize answers or interpret natural language queries.
- Inaccurate advice or hallucinations regarding university regulations can lead to serious academic penalties, missed graduation deadlines, or financial hardship.

The **University Knowledge Assistant** addresses this challenge by providing a verified, source-grounded Retrieval-Augmented Generation (RAG) system in Persian (Farsi), ensuring every provided answer is backed by exact, traceable institutional citations.

---

## 2. Goals and Non-Goals

### Primary Goals
- **Natural Language Inquiry**: Allow students and staff to ask complex procedural and policy questions in Persian.
- **Strict Evidence Grounding**: Answers must be synthesized strictly from retrieved official documents; speculative or unsupported assertions are forbidden.
- **Traceable Citations**: Every generated statement must provide verifiable source pointers (document ID, official title, page number, section heading, and exact supporting excerpt).
- **Graceful Abstention**: When information is absent or ambiguous, the system must explicitly declare that documents are not available rather than guessing.
- **Provider-Agnostic Core**: Maintain zero hard dependencies on proprietary AI platforms or proprietary vector engines.

### Non-Goals (Current Phase)
- Autonomous administrative actions (e.g., submitting course drop requests, altering grades, modifying student records).
- Automated unrestricted web crawling of the entire university internet domain during initial setup.
- Replacing official human academic advisors for formal legal or grievance adjudications.
- Complex multi-agent social orchestration when standard RAG pipelines provide superior determinism.

---

## 3. Stakeholders

| Stakeholder Group | Primary Needs & Use Cases |
|---|---|
| **Undergraduate & Graduate Students** | Clarifying enrollment prerequisites, thesis submission deadlines, tuition fees, grading appeals, leave of absence procedures. |
| **Faculty & Department Chairs** | Quick lookup of faculty bylaws, tenure requirements, curriculum committee circulars, research grant allocation terms. |
| **Administrative & Registrar Staff** | Consistent policy interpretation, reducing repetitive phone and in-person counter inquiries. |
| **System Administrators & AI Engineers** | Transparent auditing, reproducible evals, strict access control, low operational latency. |

---

## 4. System Boundaries & Deployment Context

The University Knowledge Assistant operates as an internal backend service within the university's technical infrastructure:
- **Upstream Knowledge Sources**: Authorized public web portals, published PDF regulations, administrative circulars.
- **Downstream Consumers**: University web portal chat widgets, student portal dashboards, authorized API integrations.
- **External Dependencies (Decoupled)**: Embedding models (e.g. Gemini / local models), LLM inference providers, and Vector DB (Qdrant).

```mermaid
flowchart TB
    subgraph External["External Actors & Clients"]
        Student["University Student / Staff"]
        WebPortal["University Web Portal"]
    end

    subgraph SystemBoundary["University Knowledge Assistant (Modular Monolith)"]
        API["FastAPI REST API Layer\n(api/v1)"]
        Orchestrator["Application Service & Orchestration\n(core/)"]
        Domain["Domain Contracts & Business Entities\n(domain/)"]
        
        subgraph Pipeline["RAG Subsystems (Interfaces)"]
            Ingest["Ingestion & Normalizer\n(ingestion/)"]
            Index["Vector & Lexical Indexer\n(indexing/)"]
            Retriever["Hybrid Retrieval & Reranker\n(retrieval/)"]
            Generator["Evidence Assembler & Generator\n(generation/)"]
        end
        
        StorageAdapters["Storage Adapters\n(storage/)"]
    end

    subgraph DataStores["Storage & External Engines"]
        RelationalDB[("Relational DB\n(SQLite / PostgreSQL)")]
        VectorDB[("Vector DB\n(Qdrant)")]
        LLMProvider["LLM Inference Provider\n(Gemini / Decoupled)"]
        RawStorage[("Knowledge Base\n(knowledge_base/)")]
    end

    Student -->|Natural Language Query (FA)| WebPortal
    WebPortal -->|REST HTTP /health, /query| API
    API --> Orchestrator
    Orchestrator --> Domain
    Orchestrator --> Retriever
    Retriever --> StorageAdapters
    StorageAdapters --> VectorDB
    StorageAdapters --> RelationalDB
    Retriever --> Generator
    Generator --> LLMProvider
    Ingest --> RawStorage
    Ingest --> Index
    Index --> StorageAdapters
```

---

## 5. Operational Assumptions

1. **Language Precedence**: Queries and authoritative documents are primarily written in Persian (Farsi), requiring Persian-aware text normalization (e.g. handling Persian characters, zero-width non-joiners, and bilingual English course codes).
2. **Authority Hierarchy**: National Ministry of Science regulations supersede University Council bylaws, which in turn supersede individual Faculty memos. The system must accommodate effective dates and revision numbers.
3. **Network Constraints**: The service must be capable of running in on-premise university data centers or private cloud environments with configurable outbound connectivity.

---

## 6. Long-Term Evolution Toward University AI Platform

The development trajectory follows a phased evolution:
1. **Phase 01 (Current)**: Architecture baseline, metadata contracts, testing harness, and agent protocols.
2. **Phase 02 (Milestones B–C)**: Agent-assisted public website research, raw document archiving, source registry, and manual completion.
3. **Phase 03 (Milestones D–F)**: Document parsing, Persian text processing, chunking, hybrid retrieval, answer generation with citations, and evaluation benchmarks.
4. **Phase 04 (Milestone G)**: Institutional SSO integration, role-based access control (RBAC), multi-tenant department knowledge bases, and controlled agentic workflows.
