"""Local production-mode launcher verifying built UI and persistent index."""

import argparse
import os
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

import uvicorn

from university_rag.core.config import get_settings


def _verify_local_prerequisites(root: Path) -> bool:
    settings = get_settings()
    frontend_dist = root / "frontend" / "dist"
    bm25_path = settings.resolved_index_dir / "bm25_index.json"
    meta_path = settings.resolved_index_dir / "chunks_meta.json"

    ok = True
    if not (frontend_dist / "index.html").is_file():
        print("[ERROR] Frontend build missing. Run: npm --prefix frontend run build")
        ok = False
    if not bm25_path.is_file() or not meta_path.is_file():
        print("[ERROR] Search index missing. Run: uv run python scripts/build_index.py --ocr")
        ok = False
    return ok


def _open_when_ready(url: str) -> None:
    for _ in range(30):
        try:
            with urllib.request.urlopen(f"{url}/health", timeout=1) as resp:
                if resp.status == 200:
                    webbrowser.open(url)
                    return
        except Exception:
            time.sleep(0.5)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    os.chdir(root)
    if not _verify_local_prerequisites(root):
        sys.exit(1)

    url = f"http://{args.host}:{args.port}"
    print(f"Starting University Knowledge Assistant at {url}")
    if not args.no_browser:
        threading.Thread(target=_open_when_ready, args=(url,), daemon=True).start()

    uvicorn.run(
        "university_rag.main:app",
        host=args.host,
        port=args.port,
        log_level="info",
    )


if __name__ == "__main__":
    main()
