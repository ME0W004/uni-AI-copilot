---
name: dataset-audit
description: >-
  Audits raw and curated university knowledge datasets for completeness, metadata consistency,
  SHA-256 integrity, duplicate detection, missing fields, and version conflicts. Use when evaluating
  the knowledge base after source acquisition or normalization.
---

# Dataset Audit & Integrity Verification

This skill provides step-by-step procedures to audit acquired university sources, detect anomalies, and ensure manifest compliance before downstream indexing.

## 1. Audit Scope & Pre-Flight Checks
1. Locate target manifests in `knowledge_base/manifests/`:
   - `source_manifest.json` (raw documents)
   - `document_manifest.json` (curated/normalized documents)
2. Ensure manifest files are valid JSON and load without syntax errors.

## 2. Integrity Verification Steps

### Step 1: Cryptographic Digest Verification
For every entry in `source_manifest.json`:
- Check that the referenced `local_path` exists on disk under `knowledge_base/raw/`.
- Compute the actual SHA-256 hash of the on-disk file:
  ```python
  import hashlib

  sha256 = hashlib.sha256(open(filepath, "rb").read()).hexdigest()
  ```
- Compare with the recorded `sha256`. Flag any discrepancy as file drift or corruption.

### Step 2: Duplicate Detection
- Group records by SHA-256 hash to detect identical binary documents saved under different paths.
- Group records by normalized title and category to identify conflicting versions or redundant uploads.

### Step 3: Schema Conformance Check
- Validate every record against `docs/contracts/source-record.schema.json` using `jsonschema`.
- Confirm that required fields (`source_id`, `document_id`, `title`, `category`, `source_url`, `sha256`, `retrieved_at`) are non-empty.
- Verify that dates adhere to ISO 8601 formatting.

### Step 4: Text Quality & Persian Character Health
- For curated records, verify text cleanliness:
  - Check for non-standard character encoding issues or mojibake (e.g. Arabic Yeh vs Persian Yeh, Kaf normalization).
  - Detect empty or near-empty extractions (`char_count < 50`).
  - Flag documents containing excessive OCR artifacts or repeated garbage characters.

### Step 5: Version & Recency Auditing
- Review documents within the same category for conflicting circular numbers or effective dates.
- Highlight superseded regulations that require an explicit deprecation flag.

## 3. Reporting Audit Outcomes
Compile an audit summary detailing:
- Total sources scanned and valid records count.
- Count of unique documents vs duplicates detected.
- Any hash mismatches, missing files, or validation errors.
- Actionable list of documents requiring human re-acquisition or review.
