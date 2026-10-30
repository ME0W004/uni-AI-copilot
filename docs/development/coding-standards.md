# Python Coding & Architecture Standards

This document specifies the engineering standards, patterns, and style conventions for the **University Knowledge Assistant** codebase.

---

## 1. General Principles

1. **Explicit Over Implicit**: Avoid dynamic magic, hidden monkey patching, or metaclass gymnastics.
2. **Type Safety**: Write fully typed code that satisfies `mypy --strict`.
3. **Immutability Where Feasible**: Favor immutable models (`model_config = ConfigDict(frozen=True)`) or explicit validation at boundary points.
4. **Clean Error Boundaries**: Catch low-level exceptions early and translate them into domain exceptions before reaching the API layer.

---

## 2. Language & Syntax Conventions

- Target Python 3.12+ features:
  - PEP 695 type parameter syntax where helpful.
  - Built-in generics: `list[str]`, `dict[str, Any]`, `tuple[int, ...]`, `X | None`.
- Import sorting managed exclusively by `ruff` (equivalent to `isort`):
  1. Standard library imports
  2. Third-party library imports
  3. Local application imports (`university_rag.*`)
- Line length limit: **100 characters**.
- Double quotes for strings (`"..."`) enforced by Ruff.

---

## 3. Layer Separation & Clean Architecture

### Domain Layer (`src/university_rag/domain/`)
- Contains pure Pydantic models, Enums, and domain contracts.
- **Rule**: Never import web frameworks (`fastapi`, `starlette`), database clients (`sqlalchemy`, `qdrant_client`), or external AI APIs in this layer.

### Core Layer (`src/university_rag/core/`)
- Houses `Settings` (`pydantic-settings`) and logging setup.
- **Rule**: Core provides infrastructure primitives; it does not contain business or retrieval logic.

### API Layer (`src/university_rag/api/`)
- Contains FastAPI route definitions, request/response models, and dependency injections.
- **Rule**: API endpoints should remain thin coordinators. They validate the request, invoke the appropriate domain service or orchestrator, and return the response.

### Service & Pipeline Layers (`ingestion/`, `indexing/`, `retrieval/`, `generation/`)
- Implement pipeline logic behind abstract base classes or typing Protocols.
- **Rule**: Avoid tight coupling between services; communicate via domain schemas (`SourceRecord`, `DocumentRecord`, `Citation`).

---

## 4. Error Handling Pattern

Define domain-specific exceptions inheriting from a root `UniversityRagException`:

```python
class UniversityRagException(Exception):
    """Base exception for all domain errors."""

    pass


class DocumentNotFoundError(UniversityRagException):
    """Raised when an institutional document cannot be located."""

    def __init__(self, document_id: str) -> None:
        super().__init__(f"Document '{document_id}' not found in knowledge base.")
        self.document_id = document_id
```

FastAPI exception handlers map domain exceptions to RFC 7807 problem details or clean JSON error structures.

---

## 5. Persian Text Processing Considerations

1. **Character Normalization**: Iranian universities frequently produce documents with mixed Arabic/Persian character sets (e.g. `ي` vs `ی`, `ك` vs `ک`). Always normalize using standardized character mapping.
2. **Zero-Width Non-Joiner (ZWNJ)**: Standard Persian requires ZWNJ (نیم‌فاصله) for compound words and prefixes (e.g. `می‌شود`, `دانش‌نامه`). Never blindly strip ZWNJ characters during text cleaning.
3. **Bilingual Terminology**: Course codes (e.g. `CS-101`) and Latin abbreviations must be preserved intact during normalization.
