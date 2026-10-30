---
name: source-research
description: >-
  Guides the agent through manual, section-by-section research of an authorized university
  website during Milestone B. Use when researching public institutional documents, building
  source inventories, tracking discovery progress, and recording missing or restricted resources.
---

# University Source Research Workflow

This skill defines the controlled, manual research protocol for discovering and cataloging public university documentation without automated web crawling.

## 1. Scope Boundary & Authorization Verification
1. Confirm the authorized university root URL provided by the user (e.g. `https://example.ac.ir`).
2. Strictly verify that research is restricted to public pages under the approved domain hierarchy.
3. Check `robots.txt` and institutional terms of use:
   - Obey crawl delays and disallowed paths.
   - Never attempt to access password-protected portals (e.g., faculty intranet, student grade systems, LMS).
   - If authentication is encountered, log the resource as `LOGIN_REQUIRED` and stop.

## 2. Section-by-Section Research Procedure
Examine institutional portals category by category according to `docs/research/university-taxonomy.md`:
1. **Education & Curriculum (`education`)**: Academic calendars, degree requirements, course regulations, enrollment timelines.
2. **Student Affairs (`student_affairs`)**: Dormitory regulations, scholarship conditions, welfare services, student council charters.
3. **Research & Graduate Studies (`research`)**: Thesis submission guidelines, ethics approval forms, research grant circulars.
4. **General University Administration (`regulations`, `university`)**: Institutional charters, administrative hierarchy, disciplinary bylaws.
5. **Faculties & Departments (`faculties`)**: Specific faculty guidelines and contact registries.
6. **Forms & Templates (`forms`)**: Official PDF/Word forms for leaves of absence, graduation clearances, curriculum adjustments.
7. **Official Announcements (`announcements`)**: Current term circulars and policy updates.

## 3. Document Capture & Metadata Recording
For each identified document:
1. Download the raw file into `knowledge_base/raw/<category>/<filename>`.
2. Compute the cryptographic SHA-256 digest of the downloaded byte stream.
3. Verify that the file is not a duplicate by checking existing entries in `knowledge_base/manifests/source_manifest.json`.
4. Construct a valid `SourceRecord` conforming to `docs/contracts/source-record.schema.json`.
5. Append the verified record to the source manifest.

## 4. Tracking and Reporting Anomalies
- If a link is dead (404/500), record it as `INACCESSIBLE`.
- If content requires credentials or student SSO, record it as `LOGIN_REQUIRED`.
- If text cannot be cleanly extracted, record it as `EXTRACTION_FAILED`.
- Document all anomalies in `knowledge_base/manifests/missing_sources_report.json` according to `docs/research/missing-information-protocol.md`.

## 5. Exit Criteria & Validation
- Research is complete when all planned taxonomy categories have been systematically reviewed.
- Run `dataset-audit` skill to verify integrity of all acquired assets.
