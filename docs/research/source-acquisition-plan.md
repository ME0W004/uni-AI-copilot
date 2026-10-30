# University Source Acquisition Plan (Milestone B Protocol)

This document establishes the acquisition methodology that will be executed during **Milestone B** once the user provides the authorized university website URL.

---

## 1. Principles of Responsible Institutional Research

1. **Explicit Domain Authorization**: Research is strictly restricted to the root university domain and its official subdomains provided by the project sponsors (e.g., `*.example.ac.ir`).
2. **No Automated Aggressive Scraping**: We do not deploy broad recursive web spiders that hammer university servers or trigger denial-of-service alerts. Research is performed methodically section-by-section.
3. **Respect for Access Barriers**:
   - Obey `robots.txt` disallow instructions.
   - Never attempt to bypass authentication barriers, CAPTCHAs, or student portal logins.
   - Any resource behind a login screen is categorized as `LOGIN_REQUIRED` and flagged for manual human acquisition in Milestone C.
4. **Byte-Level Preservation**: Downloaded documents are preserved in their original binary format without byte-level alteration.

---

## 2. Phased Acquisition Workflow

```mermaid
flowchart TD
    Step1["1. Domain Scope Confirmation\nObtain root URL from user"] --> Step2["2. Check robots.txt & Terms of Use"]
    Step2 --> Step3["3. Taxonomic Discovery\nReview categories sequentially"]
    Step3 --> Step4["4. Download Asset to raw/<category>/"]
    Step4 --> Step5["5. Hash Calculation (SHA-256)\nVerify deduplication"]
    Step5 --> Step6["6. Record in source_manifest.json"]
    Step6 --> Step7["7. Log Inaccessible / Blocked Links\nRecord in missing_sources_report.json"]
```

### Stage 1: Scope & Policy Verification
- Confirm the target university URL.
- Inspect `https://<domain>/robots.txt` and review sitemap references if available.

### Stage 2: Taxonomic Discovery
Systematically navigate the university's public portal hierarchy following `docs/research/university-taxonomy.md`:
1. Vice Presidency for Academic & Educational Affairs (آموزش دانشگاه)
2. Vice Presidency for Student Affairs (امور دانشجویی و رفاهی)
3. Vice Presidency for Research & Technology (پژوهش و فناوری)
4. Central Secretariat & General Regulations (دبیرخانه و قوانین عمومی)
5. Faculty & Department Portals (دانشکده‌ها)
6. Downloadable Administrative Forms (فرم‌های آموزشی و اداری)
7. Official Circulars & Announcements (بخشنامه‌ها و اطلاعیه‌ها)

### Stage 3: Asset Storage & Digest Registration
For every discovered official document:
1. Save the file to `knowledge_base/raw/<category>/<safe_filename>`.
2. Compute the cryptographic SHA-256 hash.
3. Verify that the SHA-256 does not match an existing entry in `source_manifest.json`.
4. Construct a valid `SourceRecord` according to `docs/contracts/source-record.schema.json`.

### Stage 4: Anomaly Recording
- If a document is referenced but unreachable or password-protected, record the incident in `knowledge_base/manifests/missing_sources_report.json` following `docs/research/missing-information-protocol.md`.

---

## 3. Tooling & Execution Environment
- Research will be carried out within **Google Antigravity** using the `.agents/skills/source-research/SKILL.md` workflow.
- In Milestone B, the agent will report progress after each taxonomy category, allowing the human lead to review acquired sources interactively.
