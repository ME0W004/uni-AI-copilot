---
name: rag-evaluation
description: >-
  Defines evaluation procedures for retrieval relevance, Recall@K, citation accuracy, answer faithfulness,
  abstention behavior, and Persian question-answering quality. Use when designing, benchmarking, or validating
  RAG retrieval and generation performance.
---

# RAG Evaluation & Benchmarking Workflow

This skill guides the rigorous evaluation of the University Knowledge Assistant's retrieval and answer generation pipelines.

## 1. Evaluation Dimensions (The RAG Triad + Persian Domain Specifics)

1. **Context Relevance**: Did the retrieval system fetch passages truly relevant to the institutional query?
2. **Groundedness / Faithfulness**: Is every factual claim in the generated answer supported by retrieved evidence?
3. **Answer Relevance**: Did the model directly address the student's question without evasion or tangential filler?
4. **Citation Traceability**: Are citations valid, exact, and pointing to the actual page/clause containing the supporting text?
5. **Abstention Accuracy**: When knowledge is absent or ambiguous, does the model state "اطلاعاتی در اسناد در دسترس نیست" (Information is not available in the documents) rather than hallucinating?
6. **Persian Linguistic Fluency**: Are responses written in natural, formal Persian adhering to institutional academic tone?

## 2. Test Dataset Construction Protocol
1. **Benchmark Pairs**: Maintain a curated dataset of at least 50 representative questions across all categories:
   - Factual single-hop questions (e.g., minimum passing grade for graduate courses).
   - Multi-hop procedural questions (e.g., steps required for thesis defense clearance).
   - Negative/unsupported questions (questions intentionally not covered in public documents to test abstention).
2. **Gold Standard Citations**: Every benchmark question must have ground-truth `document_id`, page number, and key text excerpt.

## 3. Metric Computation Guidelines
- **Retrieval Metrics**:
  - `Hit Rate@K` ($K \in \{3, 5, 10\}$): Fraction of queries where gold document appears in top-$K$.
  - `MRR` (Mean Reciprocal Rank): Position of the first relevant document.
- **Generation Metrics**:
  - `Faithfulness Score` (0.0 to 1.0): Percentage of claims verified by retrieved chunks.
  - `Citation Precision`: Percentage of generated citations that accurately reference source spans.
  - `Abstention Precision`: Rate of correctly declining unanswerable queries without false positives.

## 4. Evaluation Execution Procedure
1. Load evaluation benchmark from `knowledge_base/evaluations/benchmark_v1.json`.
2. Execute retrieval pipeline; record retrieved chunks and ranks.
3. Execute generation pipeline with evidence constraints.
4. Run automated evaluators (LLM-as-judge with strict rubrics and deterministic heuristic assertions).
5. Generate an evaluation scorecard and record metrics in `knowledge_base/evaluations/`.
