# Changelog

All notable changes to the University Knowledge Assistant (`university-rag`) will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-10-30

### Added
- **Phase 01: Engineering Foundation & Agent Configuration**.
- Initialized repository structure following Clean Architecture principles for a modular monolith.
- Configured Python 3.12+ runtime packaging with `uv`, `pyproject.toml`, and locked dependencies.
- Added comprehensive `.gitignore` safeguarding secrets, runtime artifacts, and unapproved raw data.
- Implemented core configuration management using `pydantic-settings` with `.env.example` template.
- Implemented operational FastAPI foundation with structured logging and `GET /health` endpoint.
- Defined formal contracts and JSON Schemas for `SourceRecord`, `DocumentRecord`, and `Citation`.
- Established agent instruction system including root `AGENTS.md`, modular `.agents/rules/`, and custom `.agents/skills/`.
- Authored engineering documentation suite: architecture overview, component model, data flow diagrams, security model, and ADR 0001.
- Implemented research protocols: university taxonomy, source acquisition methodology, and missing information protocol.
- Added automated testing suite covering configuration, schema validation, and health endpoint.
- Created environment diagnostic utility `scripts/doctor.py`.
- Configured automated GitHub Actions CI workflow (`.github/workflows/ci.yml`).
