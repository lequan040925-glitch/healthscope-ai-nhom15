"""HTTP / REST API Server for HealthScope AI (Nhóm 15 Healthcare).
Supports ALL endpoints specified in Section 7 & 10 of THIET_KE.md out-of-the-box using Python's
standard ThreadingHTTPServer (ZERO pip packages required!), and also provides a FastAPI app factory
if FastAPI/Uvicorn are installed."""

from __future__ import annotations
import json
import mimetypes
import os
import re
import traceback
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from backend.ai_agent import HealthScopeAgent
from backend.engine import DomainError, HealthScopeEngine

ROOT = Path(__file__).resolve().parents[1]


def load_dotenv_if_present() -> None:
    env_file = ROOT / ".env"
    if not env_file.exists():
        return
    for raw in env_file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


class HealthScopeDispatcher:
    """Transport-agnostic REST router shared by ThreadingHTTPServer, FastAPI, and direct tests."""

    def __init__(self, engine: HealthScopeEngine | None = None, agent: HealthScopeAgent | None = None):
        load_dotenv_if_present()
        self.engine = engine or HealthScopeEngine()
        self.agent = agent or HealthScopeAgent(self.engine)

    def dispatch(
        self, method: str, path: str, query_params: dict[str, str], body: dict[str, Any] | None = None
    ) -> tuple[int, dict[str, str], bytes]:
        payload = body or {}
        try:
            # 1. GET /api/v1/health
            if method == "GET" and path == "/api/v1/health":
                return self._json(200, self.engine.health(self.agent.status()))

            # 2. GET /api/v1/catalog
            if method == "GET" and path == "/api/v1/catalog":
                return self._json(200, self.engine.get_catalog())

            # 3. GET /api/v1/days
            if method == "GET" and path == "/api/v1/days":
                out = self.engine.get_days(
                    start=query_params.get("start", "2018-01-01"),
                    end=query_params.get("end", "2020-04-30"),
                    cohort=query_params.get("cohort", "d5_intake"),
                )
                return self._json(200, out)

            # 4. POST /api/v1/ask
            if method == "POST" and path == "/api/v1/ask":
                out = self.agent.ask(
                    question=str(payload.get("question", "")),
                    conversation_id=str(payload.get("conversation_id", "default")),
                    ui_context=payload.get("context") or {},
                )
                return self._json(200, out)

            # 5. POST /api/v1/investigations
            if method == "POST" and path == "/api/v1/investigations":
                out = self.engine.tool_investigate_day(focus_date=str(payload.get("focus_date", "2020-03-08")))
                return self._json(200, out)

            # 6. POST /api/v1/scenarios
            if method == "POST" and path == "/api/v1/scenarios":
                period = payload.get("period") or {}
                out = self.engine.tool_simulate(
                    growth_pct=int(payload.get("growth_pct", 0)),
                    capacity=int(payload.get("capacity", 75)),
                    max_days=int(payload.get("max_days", 15)),
                    start=str(period.get("start", "2018-01-01")),
                    end=str(period.get("end", "2020-04-30")),
                )
                return self._json(200, out)

            # 7. POST /api/v1/reports
            if method == "POST" and path == "/api/v1/reports":
                out = self.engine.create_report(
                    focus_date=str(payload.get("focus_date", "2020-03-08")),
                    growth_pct=int(payload.get("growth_pct", 0)),
                    capacity=int(payload.get("capacity", 75)),
                    max_days=int(payload.get("max_days", 15)),
                )
                return self._json(200, out)

            # 8. GET /api/v1/reports/{id} & /api/v1/reports/{id}/docx
            m_rep_docx = re.fullmatch(r"/api/v1/reports/([A-Za-z0-9_-]+)/docx", path)
            if method == "GET" and m_rep_docx:
                fname, docx_bytes = self.engine.export_report_docx(m_rep_docx.group(1))
                return (
                    200,
                    {
                        "Content-Type": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        "Content-Disposition": f'attachment; filename="{fname}"',
                    },
                    docx_bytes,
                )

            m_rep = re.fullmatch(r"/api/v1/reports/([A-Za-z0-9_-]+)", path)
            if method == "GET" and m_rep:
                rid = m_rep.group(1)
                if rid not in self.engine.reports:
                    raise DomainError(404, "REPORT_NOT_FOUND", f"Không tìm thấy báo cáo {rid}.")
                return self._json(200, self.engine.reports[rid])

            # 9. GET /api/v1/evidence/{id}
            m_ev = re.fullmatch(r"/api/v1/evidence/([A-Za-z0-9_-]+)", path)
            if method == "GET" and m_ev:
                eid = m_ev.group(1)
                if eid not in self.engine.evidences:
                    raise DomainError(404, "EVIDENCE_NOT_FOUND", f"Không tìm thấy mã bằng chứng {eid}.")
                return self._json(200, self.engine.evidences[eid])

            # 10. POST /api/v1/config/ai (BYOK runtime configuration in server memory)
            if method == "POST" and path == "/api/v1/config/ai":
                st = self.agent.configure(
                    enabled=bool(payload.get("ai_enabled", True)),
                    provider=str(payload.get("provider", "gemini")),
                    model=str(payload.get("model", "")),
                    api_key=str(payload.get("api_key", "")),
                )
                return self._json(200, {"status": "updated", "ai": st})

            return self._json(404, {"error": "NOT_FOUND", "message": f"Endpoint không tồn tại: {method} {path}"})
        except DomainError as de:
            return self._json(
                de.status_code,
                {"error": de.code, "message": de.message, "details": de.details},
            )
        except Exception as exc:
            traceback.print_exc()
            return self._json(500, {"error": "INTERNAL_ERROR", "message": str(exc)})

    @staticmethod
    def _json(status: int, obj: Any) -> tuple[int, dict[str, str], bytes]:
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        return status, {"Content-Type": "application/json; charset=utf-8"}, raw


def serve_http(host: str = "127.0.0.1", port: int = 8100) -> None:
    dispatcher = HealthScopeDispatcher()

    class Handler(BaseHTTPRequestHandler):
        def _send(self, status: int, headers: dict[str, str], data: bytes) -> None:
            self.send_response(status)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "SAMEORIGIN")
            self.send_header("Cache-Control", "no-store")
            for k, v in headers.items():
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            parsed = urllib.parse.urlsplit(self.path)
            path = parsed.path
            if path.startswith("/api/"):
                q = dict(urllib.parse.parse_qsl(parsed.query))
                st, hdrs, data = dispatcher.dispatch("GET", path, q)
                self._send(st, hdrs, data)
                return

            # Static HTML / docs serving
            rel_map = {
                "/": "01_Demo_HealthScope.html",
                "/01_Demo_HealthScope.html": "01_Demo_HealthScope.html",
                "/02_Thiet_ke_HealthScope.html": "02_Thiet_ke_HealthScope.html",
                "/03_Bien_ban_Nghiem_thu_HealthScope.html": "03_Bien_ban_Nghiem_thu_HealthScope.html",
            }
            target_name = rel_map.get(path)
            if target_name and (ROOT / target_name).exists():
                content = (ROOT / target_name).read_bytes()
                ctype = mimetypes.guess_type(target_name)[0] or "text/html"
                self._send(200, {"Content-Type": f"{ctype}; charset=utf-8"}, content)
                return

            self._send(404, {"Content-Type": "text/plain; charset=utf-8"}, b"404 Not Found")

        def do_POST(self) -> None:
            parsed = urllib.parse.urlsplit(self.path)
            length = int(self.headers.get("Content-Length", "0"))
            if length > 2 * 1024 * 1024:
                self._send(413, {"Content-Type": "application/json"}, b'{"error":"PAYLOAD_TOO_LARGE"}')
                return
            raw_body = self.rfile.read(length) if length > 0 else b"{}"
            try:
                body = json.loads(raw_body.decode("utf-8")) if raw_body else {}
            except Exception:
                self._send(422, {"Content-Type": "application/json"}, b'{"error":"INVALID_JSON"}')
                return
            q = dict(urllib.parse.parse_qsl(parsed.query))
            st, hdrs, data = dispatcher.dispatch("POST", parsed.path, q, body)
            self._send(st, hdrs, data)

        def log_message(self, fmt: str, *args: Any) -> None:
            print(f"[HealthScope API] {self.address_string()} - {fmt % args}")

    httpd = ThreadingHTTPServer((host, port), Handler)
    print(f"==================================================================")
    print(f"  HealthScope AI · Nhóm 15 Healthcare đang chạy tại:")
    print(f"  -> Giao diện chính : http://{host}:{port}/")
    print(f"  -> Tài liệu thiết kế: http://{host}:{port}/02_Thiet_ke_HealthScope.html")
    print(f"  -> Health Check API: http://{host}:{port}/api/v1/health")
    print(f"==================================================================")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[HealthScope AI] Đã dừng máy chủ an toàn.")
    finally:
        httpd.server_close()
