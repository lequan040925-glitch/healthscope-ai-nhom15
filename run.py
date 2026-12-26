"""Entry point to launch HealthScope AI Web Application & REST API Server."""

from __future__ import annotations
import os
import sys
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.server import load_dotenv_if_present, serve_http


def main() -> None:
    load_dotenv_if_present()
    host = os.getenv("APP_HOST", "127.0.0.1").strip() or "127.0.0.1"
    port = int(os.getenv("APP_PORT", "8100"))
    if "--no-browser" not in sys.argv:
        try:
            webbrowser.open(f"http://{host}:{port}/")
        except Exception:
            pass
    serve_http(host=host, port=port)


if __name__ == "__main__":
    main()
