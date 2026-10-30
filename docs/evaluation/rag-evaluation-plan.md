# RAG Evaluation Plan & Benchmark Strategy

This document details the evaluation framework, metrics, benchmark dataset design, and quality thresholds for the **University Knowledge Assistant**.

---

## 1. Evaluation Objectives

In an institutional RAG system, answering questions incorrectly is far more damaging than refusing to answer. Therefore, the evaluation strategy prioritizes:
1. **Faithfulness / Groundedness**: Every statement must be directly verifiable against retrieved source passages.
2. **Citation Accuracy**: Every citation must link directly to an authentic document, page, and excerpt.
3. **Abstention Discipline**: The system must consistently abstain when asked about policies that do not exist in the knowledge base.
4. **Persian Linguistic Quality**: Clear, grammatically correct academic Persian suitable for a university communication channel.

---

## 2. Benchmark Dataset Structure

In Milestone F, we will construct an initial curated benchmark dataset of 50+ question-answer pairs (`knowledge_base/evaluations/benchmark_v1.json`).

The benchmark questions are partitioned into three test categories:

| Test Category | Proportion | Purpose | Example Question (Persian) |
|---|---|---|---|
| **Factual Single-Hop** | 40% | Test exact retrieval of clear regulations and numeric thresholds. | حداقل نمره قبولی در دروس کارشناسی چند است؟ (What is the minimum passing grade in undergraduate courses?) |
| **Multi-Hop / Procedural** | 35% | Test synthesizing steps across multiple sections or forms. | مراحل و مدارک لازم برای تقاضای مرخصی تحصیلی چیست؟ (What are the steps and documents required to apply for a leave of absence?) |
| **Negative / Unanswerable** | 25% | Test whether the model correctly abstains on out-of-corpus queries. | شرایط دریافت وام خرید خودرو برای دانشجویان چیست؟ (What are the conditions for student car loans? - Fictitious/Absent) |

---

## 3. Core Evaluation Metrics

```mermaid
flowchart TD
    subgraph RetrievalMetrics["1. Retrieval Quality"]
        HR["Hit Rate@K (K=3, 5)\nTarget: >= 85%"]
        MRR["Mean Reciprocal Rank (MRR)\nTarget: >= 0.75"]
    end

    subgraph GenerationMetrics["2. Generation & Evidence Quality"]
        Faith["Faithfulness / Groundedness\nTarget: >= 90%"]
        AnsRel["Answer Relevance\nTarget: >= 85%"]
        CitePrec["Citation Precision\nTarget: >= 95%"]
    end

    subgraph SafetyMetrics["3. Safety & Boundary Quality"]
        Abstain["Abstention Precision\nTarget: >= 95%"]
        ZeroHalluc["Zero Fabricated Citations\nTarget: 100%"]
    end
```

### 3.1. Retrieval Metrics
- **Hit Rate@K**: Percentage of benchmark queries where at least one ground-truth gold chunk is in the top-$K$ retrieved passages.
- **MRR (Mean Reciprocal Rank)**: Evaluates whether the primary authoritative document appears near the top of the retrieval list.

### 3.2. Generation Metrics
- **Faithfulness Score**: Evaluated via automated LLM-as-judge with deterministic assertion verification:
  $$\text{Faithfulness} = \frac{\text{Number of Claims Supported by Evidence}}{\text{Total Claims Made}}$$
- **Citation Precision**:
  $$\text{Citation Precision} = \frac{\text{Number of Validated Citations}}{\text{Total Citations Generated}}$$
- **Abstention Precision**: Accuracy of the model in returning the official abstention message when querying the Negative test category.

---

## 4. Evaluation Execution Procedure (Milestone F)

1. **Automated Batch Run**:
   A dedicated CLI runner (`src/university_rag/evaluation/eval_runner.py`) iterates over `benchmark_v1.json`.
2. **Deterministic Pre-Checks**:
   Validates citation excerpts using regex and character overlap against retrieved passages.
3. **LLM Judge Scoring**:
   Evaluates answer completeness and faithfulness using a structured prompt with temperature 0.0.
4. **Scorecard Generation**:
   Produces a Markdown and JSON evaluation report in `knowledge_base/evaluations/` summarizing pass/fail status against target thresholds.
