# Developer Environment Setup Guide

This guide walks developers through setting up the **University Knowledge Assistant** on a fresh workstation.

---

## 1. System Requirements

- **Operating System**: Windows 10/11, macOS, or Linux.
- **Python**: Python 3.12 or 3.13 (Python 3.13.3 tested).
- **Package Manager**: `uv` (version 0.5+).
- **Git**: Version 2.40+.

---

## 2. Step-by-Step Installation (Windows PowerShell)

### Step 1: Clone Repository
```powershell
git clone <repository-url>
cd university-rag
```

### Step 2: Install Dependencies via `uv`
`uv` automatically detects `.python-version`, creates a local virtual environment in `.venv/`, and installs all locked dependencies:
```powershell
uv sync
```

### Step 3: Configure Environment Variables
Create your local `.env` configuration file from the template:
```powershell
Copy-Item .env.example .env
```
*(No API keys or external services are needed to run the Phase 01 backend).*

### Step 4: Run Environment Diagnostics
Verify that all system tools and dependencies are correctly installed:
```powershell
uv run python scripts/doctor.py
```
Expected output:
```text
[OK] Python Version: 3.13.3
[OK] Package Manager: uv
[OK] Git Version: 2.x
[OK] Virtual Environment: Active (.venv)
[OK] Core Dependencies: Installed
[OK] Dev Dependencies: Installed
System is ready for development.
```

---

## 3. Running the Backend Server

Start the FastAPI application in development mode with auto-reload:

```powershell
uv run uvicorn university_rag.main:app --host 0.0.0.0 --port 8000 --reload
```

Verify service availability:
```powershell
Invoke-RestMethod -Uri http://localhost:8000/health
```

Access API Documentation:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc UI: `http://localhost:8000/redoc`

---

## 4. Running Quality Checks & Tests

Execute the standardized verification commands:

```powershell
# Run unit and integration tests
uv run pytest -v

# Run code formatting check
uv run ruff format --check .

# Run linter
uv run ruff check .

# Run static type checker
uv run mypy src tests scripts

# Run all checks in one line
uv run ruff format --check . ; uv run ruff check . ; uv run mypy src tests scripts ; uv run pytest
```

---

## 5. Troubleshooting & FAQ

### Issue: `uv` is not recognized
- Ensure `uv` is installed:
  ```powershell
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  ```
  Or install via pip: `pip install uv`. Restart your PowerShell terminal.

### Issue: Port 8000 already in use
- Change the port in your local `.env` file (`PORT=8001`) or pass `--port 8001` to `uvicorn`.

### Issue: Missing LLM API Key warnings
- In Phase 01, LLM credentials are intentionally optional. The application will start and `/health` will return 200 OK without any keys.
