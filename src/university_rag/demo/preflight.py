"""Check prerequisites for the local evidence-search presentation."""

import logging
from pathlib import Path

from university_rag.retrieval.corpus import load_corpus

logger = logging.getLogger(__name__)


def verify_prerequisites(root: Path) -> bool:
    """Fail before launch when the frontend or integrity-checked corpus is absent."""
    dist = root / "frontend" / "dist"
    if not (dist / "index.html").is_file() or not (dist / "assets").is_dir():
        logger.error("Frontend is not built. Run npm install and npm run build in frontend/.")
        return False
    try:
        corpus, _ = load_corpus(root)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        logger.error("Evidence corpus unavailable or invalid (%s).", type(exc).__name__)
        return False
    if not corpus:
        logger.error("Evidence corpus is empty.")
        return False
    logger.info("Evidence corpus passed integrity checks: %d provisional passages.", len(corpus))
    return True
