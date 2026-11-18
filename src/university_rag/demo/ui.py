"""HTML Web Dashboard loader for University Knowledge Assistant Stakeholder Demo."""

from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def get_demo_html() -> str:
    """Return self-contained HTML/CSS/JavaScript web dashboard from templates."""
    template_path = Path(__file__).resolve().parent / "templates" / "dashboard.html"
    return template_path.read_text(encoding="utf-8")
