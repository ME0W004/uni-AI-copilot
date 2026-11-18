"""Automated launcher script for University Knowledge Assistant Stakeholder Demo.

Checks environment integrity, verifies knowledge base sources, starts the FastAPI server,
and automatically opens the interactive presentation dashboard in the default browser.
"""

from __future__ import annotations

import contextlib
import logging
import os
import sys
import threading
import time
import webbrowser
from pathlib import Path

import uvicorn

from university_rag.demo.preflight import verify_prerequisites

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("demo_launcher")


def open_browser_when_ready(server: uvicorn.Server, url: str) -> None:
    """Open the browser only after this server successfully starts."""
    while not server.started and not server.should_exit:
        time.sleep(0.1)
    if server.started:
        logger.info("Opening local evidence demo: %s", url)
        webbrowser.open_new_tab(url)


def main() -> int:
    """Run interactive demonstration server."""
    reconfig_out = getattr(sys.stdout, "reconfigure", None)
    if callable(reconfig_out):
        with contextlib.suppress(Exception):
            reconfig_out(encoding="utf-8")

    print("=" * 75)
    print("🎓 سامانه دستیار هوشمند دانش دانشگاهی (نسخه ارائه به ذی‌نفعان)")
    print("   University Knowledge Assistant — Stakeholder Interactive Demo")
    print("   دانشگاه شهید مدنی آذربایجان | Azarbaijan Shahid Madani University")
    print("=" * 75)

    repo_root = Path(__file__).resolve().parent.parent
    os.chdir(repo_root)
    if not verify_prerequisites(repo_root):
        print("❌ پیش‌نیازهای پایگاه دانش تامین نشده است.")
        return 1

    host = "127.0.0.1"
    port = 8000
    demo_url = f"http://{host}:{port}/chat"

    print(f"🚀 در حال راه‌اندازی سرور روی {host}:{port}...")
    print(f"🌐 جست‌وجوی آزمایشی در اسناد: {demo_url}")
    print(f"🌐 آدرس داشبورد مدیریتی (اختیاری): http://{host}:{port}/demo")
    print("💡 برای خروج از برنامه، کلیدهای Ctrl+C را در این پنجره فشار دهید.")
    print("-" * 75)

    config = uvicorn.Config("university_rag.main:app", host=host, port=port, log_level="info")
    server = uvicorn.Server(config)
    threading.Thread(
        target=open_browser_when_ready,
        args=(server, demo_url),
        daemon=True,
    ).start()

    try:
        server.run()
    except KeyboardInterrupt:
        print("\n👋 سرور دمو با موفقیت متوقف شد.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
