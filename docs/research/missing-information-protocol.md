# Missing Information & Anomaly Protocol

During website research and knowledge base curation, documents or sections will inevitably be inaccessible, outdated, or absent.

This protocol standardizes the classification and reporting of information gaps so that **human reviewers can easily triage and remediate them during Milestone C**.

---

## 1. Anomaly Classifications

Every discovered gap or anomaly must be categorized into exactly one of the following classes:

| Classification Code | Description | Typical Scenario | Actionable Remediation |
|---|---|---|---|
| `NOT_FOUND` | Expected information or regulation does not exist anywhere on public portals. | e.g., No published policy regarding undergraduate transfer credits between universities. | Human reviewer must contact the university registrar office or obtain an official document copy. |
| `INACCESSIBLE` | A link is published on the website, but yields an HTTP error (404, 500, broken link). | e.g., Link to "Academic Calendar 1403-1404" returns 404 Not Found. | Human reviewer or agent inspects archive.org or requests the corrected URL from webmaster. |
| `LOGIN_REQUIRED` | The resource is protected by authentication (SSO, student portal, faculty intranet). | e.g., Thesis defense forms require logging into the Golestan / SAMA portal. | Human developer logs in manually and downloads the file into `knowledge_base/raw/forms/`. |
| `EXTRACTION_FAILED` | File downloaded successfully, but text cannot be extracted (corrupted, encrypted, scanned image without OCR). | e.g., Scanned PDF circular containing handwritten or low-resolution image without text layer. | Human reviewer runs high-quality Persian OCR or obtains the native Word version. |
| `AMBIGUOUS_CONFLICTING`| Two or more documents contain contradictory rules or clauses. | e.g., 1400 bylaw says minimum passing grade is 12, but 1402 circular states it is 10. | Human domain specialist determines which circular is currently active and superseding. |
| `POTENTIALLY_OUTDATED`| Document is available, but refers to an expired academic year or superseded policy. | e.g., Tuition schedule published in 1398 with no updated schedule available. | Flag as superseded; prompt human reviewer to verify if a more recent update was issued. |
| `MANUAL_REQUIRED` | Document exists only in physical print or requires non-web acquisition. | e.g., Campus clinic physical exam handbook. | Physical scanning and manual curation required. |

---

## 2. Machine-Readable Anomaly Report Format

All anomalies discovered during research are recorded in `knowledge_base/manifests/missing_sources_report.json` using this schema:

```json
[
  {
    "report_id": "ANOM-EDU-001",
    "category": "education",
    "title": "تقویم آموزشی نیمسال اول سال تحصیلی ۱۴۰۳-۱۴۰۴",
    "classification": "INACCESSIBLE",
    "discovered_url": "https://example.ac.ir/edu/calendar-1403-1.pdf",
    "referring_page": "https://example.ac.ir/edu/announcements",
    "observed_issue": "HTTP 404 Not Found returned when fetching the calendar link.",
    "impact_severity": "HIGH",
    "suggested_action": "Check university telegram channel or contact education secretariat for the updated PDF.",
    "resolved": false,
    "resolution_notes": null
  }
]
```

---

## 3. Human Triage Workflow (Milestone C)

1. **Review**: The human developer runs an audit script that parses `missing_sources_report.json`.
2. **Prioritize**: Items marked `HIGH` severity (e.g. general academic regulations, current calendar) are addressed first.
3. **Resolve**: The human acquires the file, saves it to `knowledge_base/raw/<category>/`, generates the `SourceRecord`, and flips `"resolved": true`.
4. **Re-audit**: Run `dataset-audit` skill to ensure the missing report is cleared before proceeding to ingestion.
