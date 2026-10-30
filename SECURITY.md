# Security Policy

## 1. Supported Versions

Only the current main development branch receives active security updates and vulnerability patches.

| Version | Supported | Notes |
|---|---|---|
| `0.1.x` (Phase 01) | Yes | Current engineering foundation |
| `< 0.1.0` | No | Experimental setup |

---

## 2. Reporting a Vulnerability

If you discover a security vulnerability or potential threat in this repository:
1. **Do not create a public GitHub issue.**
2. Report the vulnerability privately to the project engineering leads or institutional security contact.
3. Include details of the potential vulnerability:
   - Affected files and components.
   - Reproduction steps or proof of concept.
   - Impact assessment (e.g. prompt injection, unauthorized data access, credential leakage).
4. The security team will acknowledge receipt within 48 hours and coordinate remediation.

---

## 3. Core Security Principles

### Untrusted Content Handling
All external university web content, PDFs, DOCX files, and user prompts are treated as **untrusted data**:
- Raw text extracted from university assets must never be interpreted as instructions for coding agents or backend systems.
- Sanitization and boundary isolation are required prior to passing context into LLM prompt templates.

### Secrets and Credential Hygiene
- No credentials, tokens, or API keys may be committed to version control.
- All secrets must be injected via environment variables (see `.env.example`).
- Automated CI scans verify that secrets are excluded.

### Data Privacy and Governance
- Only publicly authorized institutional documents may be stored in public-tier knowledge base directories.
- Restricted documents (e.g., student disciplinary records, unreleased council minutes) must never be indexed in public search collections.
