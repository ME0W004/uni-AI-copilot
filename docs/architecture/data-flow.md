# Data Flow & Lifecycle Architectures

This document details the two primary data flow pathways of the University Knowledge Assistant:
1. **Development-Time Acquisition Workflow** (Data collection and curation)
2. **Runtime RAG Execution Workflow** (Query retrieval, synthesis, and citation verification)

---

## 1. Development-Time Acquisition Workflow

The acquisition workflow operates during system preparation (Milestones B & C). It is an agent-assisted, human-in-the-loop process designed to build a high-quality, verified institutional corpus without unconstrained web crawling.

```mermaid
flowchart TD
    subgraph Target["Authorized University Domain"]
        PublicWeb["University Public Website\n(e.g., example.ac.ir)"]
        RobotsTxt["robots.txt & Policies"]
    end

    subgraph AgentAssistedResearch["Antigravity Research Session (Milestone B)"]
        ScopeCheck["Verify Domain Scope & Crawl Policy"]
        SectionReview["Section-by-Section Exploration\n(Taxonomy Categories)"]
        DocDownload["Download Original Documents\n(PDF / DOCX / HTML)"]
        HashCalc["Compute Cryptographic SHA-256"]
        DupCheck["Deduplication & Collision Check"]
        ManifestGen["Create SourceRecord Entry"]
    end

    subgraph StorageLayout["Local Knowledge Base"]
        RawStore["knowledge_base/raw/<category>/"]
        SourceManifest["knowledge_base/manifests/source_manifest.json"]
        MissingReport["knowledge_base/manifests/missing_sources_report.json"]
    end

    subgraph HumanCompletion["Human Review (Milestone C)"]
        Reviewer["Domain Specialist / Human Developer"]
        SupplyMissing["Supply Inaccessible / Offline Documents"]
    end

    PublicWeb --> ScopeCheck
    RobotsTxt --> ScopeCheck
    ScopeCheck --> SectionReview
    SectionReview --> DocDownload
    DocDownload --> HashCalc
    HashCalc --> DupCheck
    DupCheck -->|New Document| RawStore
    DupCheck -->|Metadata| ManifestGen
    ManifestGen --> SourceManifest
    SectionReview -->|Blocked / 404 / Login| MissingReport
    MissingReport --> Reviewer
    Reviewer --> SupplyMissing
    SupplyMissing --> DocDownload
```

### Key Phases of Development Acquisition
1. **Scope Verification**: Confirming the authorized domain and obeying robots.txt directives.
2. **Taxonomic Discovery**: Exploring education, student affairs, research, and faculty portals.
3. **Immutable Raw Storage**: Storing files byte-for-byte in `knowledge_base/raw/`.
4. **Source Inventory**: Generating `SourceRecord` entries in `source_manifest.json`.
5. **Anomaly Triage**: Logging missing, login-protected, or broken documents into `missing_sources_report.json` for manual human completion.

---

## 2. Runtime RAG Execution Workflow

The runtime pipeline executes when an end user submits an inquiry through the API. It coordinates parsing, retrieval, evidence synthesis, and citation validation.

```mermaid
sequenceDiagram
    autonumber
    actor User as Student / Staff
    participant API as FastAPI API Router
    participant Retriever as Hybrid Retriever
    participant VectorStore as Vector DB (Qdrant)
    participant LexicalStore as Lexical Index (BM25)
    participant Reranker as Cross-Encoder Reranker
    participant Generator as Context Assembler & LLM
    participant Verifier as Citation Verifier

    User->>API: POST /api/v1/query (Question in Persian)
    API->>Retriever: query_knowledge(query_text, filters)
    
    par Parallel Retrieval
        Retriever->>VectorStore: Dense Semantic Search (Embedding Similarity)
        VectorStore-->>Retriever: Top-20 Dense Chunks
    and
        Retriever->>LexicalStore: Sparse Keyword Search (BM25 Match)
        LexicalStore-->>Retriever: Top-20 Lexical Chunks
    end

    Retriever->>Retriever: Reciprocal Rank Fusion (RRF)
    Retriever->>Reranker: Top-25 Merged Candidate Chunks
    Reranker-->>Retriever: Top-5 High-Precision Chunks
    Retriever-->>API: Evidence Context Chunks

    API->>Generator: synthesize_answer(query_text, evidence_chunks)
    Generator->>Generator: Construct Grounded Prompt with Boundary Tags
    Generator-->>API: Raw Persian Answer + Citation Candidates

    API->>Verifier: verify_citations(raw_answer, evidence_chunks)
    alt Citations Verified
        Verifier-->>API: Validated Citations with Excerpts
    else Unsupported Claims Detected
        Verifier-->>API: Filter Unverified Claims / Force Abstention
    end

    API-->>User: 200 OK (Structured Answer + Traceable Citations)
```

### Detailed Runtime Processing Stages

1. **Ingestion & Indexing (Offline Prep)**:
   - Raw documents are parsed into text and tables.
   - Text is normalized (Persian character cleanup, ZWNJ preservation).
   - Documents are hierarchically chunked into semantic units (300–600 tokens).
   - Dense embeddings and sparse tokens are indexed in Qdrant and BM25.

2. **Query Processing & Retrieval**:
   - The user's Persian query is normalized and embedded.
   - Hybrid search executes dense vector similarity and sparse BM25 scoring in parallel.
   - Reciprocal Rank Fusion (RRF) combines candidate ranks.
   - A cross-encoder reranker scores the top candidates to eliminate semantic false positives.

3. **Grounded Generation & Verification**:
   - Candidate chunks are formatted into an isolated evidence block.
   - The LLM synthesizes an answer strictly grounded in the provided evidence.
   - If evidence is insufficient, the system abstains with an explicit notice.
   - Post-generation citation verification ensures cited page numbers and text excerpts match retrieved chunks.
