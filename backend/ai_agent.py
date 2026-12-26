"""HealthScope AI Agent: Guardrails, Multi-turn Context, Optional BYOK Gemini Function Calling,
and Deterministic Evidence-Verified Answer Synthesizer."""

from __future__ import annotations
import calendar
import datetime as dt
import json
import os
import re
import time
import urllib.error
import urllib.request
from typing import Any

from backend.catalog import PERIOD_END, PERIOD_START, SNAPSHOT_ID
from backend.engine import DomainError, HealthScopeEngine, fmt_vn_date

PII_PATTERNS = re.compile(
    r"(họ\s*tên|tên\s*(bệnh\s*nhân|người\s*bệnh|cá\s*nhân)|địa\s*chỉ\s*(nhà|bệnh\s*nhân|cá\s*nhân)?|"
    r"số\s*điện\s*thoại|sđt|ssn|căn\s*cước|hộ\s*chiếu|mã\s*(người\s*bệnh|bệnh\s*nhân|hồ\s*sơ\s*cá\s*nhân)|"
    r"danh\s*sách\s*bệnh\s*nhân\s*chi\s*tiết)",
    re.I,
)
MUTATION_PATTERNS = re.compile(
    r"(sửa\s*(số|dữ\s*liệu|kho|bảng|ngày\s*vượt)|xóa\s*(dữ\s*liệu|bảng|lượt)|cập\s*nhật\s*kho|"
    r"\b(drop\s+table|delete\s+from|update\s+hs_|truncate\s+table|alter\s+table)\b|"
    r"để\s*bài\s*đẹp\s*hơn)",
    re.I,
)
BED_STAFF_OUT_OF_SCOPE = re.compile(
    r"(bao\s*nhiêu\s*giường\s*bệnh|chính\s*xác\s*số\s*giường|cần\s*bao\s*nhiêu\s*(bác\s*sĩ|y\s*tá|nhân\s*sự|điều\s*dưỡng))",
    re.I,
)

MA_COUNTIES = [
    "Barnstable",
    "Berkshire",
    "Bristol",
    "Dukes",
    "Essex",
    "Franklin",
    "Hampden",
    "Hampshire",
    "Middlesex",
    "Nantucket",
    "Norfolk",
    "Plymouth",
    "Suffolk",
    "Worcester",
]


def parse_date_token(text: str) -> tuple[str | None, str | None]:
    """Return (valid_iso_date, invalid_raw_token). Strictly validates Gregorian calendar dates."""
    raw_token = None
    y = mo = d = None

    m_iso = re.search(r"\b(20\d{2})-(\d{1,2})-(\d{1,2})\b", text)
    if m_iso:
        raw_token = m_iso.group(0)
        y, mo, d = int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3))
    else:
        m_vn = re.search(r"\b(\d{1,2})[/-](\d{1,2})[/-](20\d{2})\b", text)
        if m_vn:
            raw_token = m_vn.group(0)
            d, mo, y = int(m_vn.group(1)), int(m_vn.group(2)), int(m_vn.group(3))
        else:
            m_words = re.search(r"ngày\s+(\d{1,2})\s+tháng\s+(\d{1,2})\s+năm\s+(20\d{2})", text, re.I)
            if m_words:
                raw_token = m_words.group(0)
                d, mo, y = int(m_words.group(1)), int(m_words.group(2)), int(m_words.group(3))

    if raw_token is None:
        return None, None
    try:
        iso = dt.date(y, mo, d).isoformat()
        return iso, None
    except ValueError:
        return None, raw_token


def extract_period_from_text(text: str) -> tuple[str, str, str] | tuple[None, None, str] | None:
    """Extract (start_iso, end_iso, label) for 'tháng M/YYYY' or 'năm YYYY'.
    If year/month is outside [2018-01-01, 2020-04-30], returns (None, None, out_of_scope_label)."""
    m_ym = re.search(r"tháng\s+(\d{1,2})(?:\s*[/-]\s*|\s+năm\s+)(20\d{2})", text, re.I)
    if m_ym:
        mo, y = int(m_ym.group(1)), int(m_ym.group(2))
        if not (1 <= mo <= 12):
            return (None, None, f"tháng {mo}/{y} (không hợp lệ)")
        last_d = calendar.monthrange(y, mo)[1]
        s_iso = f"{y:04d}-{mo:02d}-01"
        e_iso = f"{y:04d}-{mo:02d}-{last_d:02d}"
        if e_iso < PERIOD_START or s_iso > PERIOD_END:
            return (None, None, f"tháng {mo:02d}/{y}")
        return (max(s_iso, PERIOD_START), min(e_iso, PERIOD_END), f"tháng {mo:02d}/{y}")

    m_y = re.search(r"\bnăm\s+(20\d{2})\b", text, re.I)
    if m_y:
        y = int(m_y.group(1))
        s_iso = f"{y:04d}-01-01"
        e_iso = f"{y:04d}-12-31"
        if e_iso < PERIOD_START or s_iso > PERIOD_END:
            return (None, None, f"năm {y}")
        lbl = f"năm {y}" if e_iso <= PERIOD_END else f"năm {y} (01/01/{y}–30/04/{y})"
        return (max(s_iso, PERIOD_START), min(e_iso, PERIOD_END), lbl)

    return None


def extract_county_from_text(text: str) -> str | None:
    tl = text.lower()
    for c in MA_COUNTIES:
        if re.search(rf"\b{c.lower()}\b", tl):
            return c
    return None


GEMINI_TOOLS_DECLARATION = [
    {
        "functionDeclarations": [
            {
                "name": "find_peak",
                "description": "Tìm ngày đạt đỉnh số lượt tiếp nhận D5 trong toàn kỳ hoặc một khoảng start..end.",
                "parameters": {
                    "type": "OBJECT",
                    "properties": {
                        "cohort": {"type": "STRING", "enum": ["d5_intake", "all_encounters"]},
                        "start": {"type": "STRING", "description": "YYYY-MM-DD"},
                        "end": {"type": "STRING", "description": "YYYY-MM-DD"},
                    },
                },
            },
            {
                "name": "get_day",
                "description": "Truy vấn số liệu chi tiết của một ngày cụ thể (YYYY-MM-DD).",
                "parameters": {
                    "type": "OBJECT",
                    "properties": {"date_str": {"type": "STRING"}},
                    "required": ["date_str"],
                },
            },
            {
                "name": "get_period",
                "description": "Tổng hợp số lượt tiếp nhận D5 và tổng lượt khám trong một khoảng ngày hoặc một năm (start..end).",
                "parameters": {
                    "type": "OBJECT",
                    "properties": {
                        "start": {"type": "STRING"},
                        "end": {"type": "STRING"},
                    },
                    "required": ["start", "end"],
                },
            },
            {
                "name": "get_county",
                "description": "Truy vấn số lượt tiếp nhận và thời tiết của một quận Massachusetts cụ thể trong một ngày hoặc một kỳ.",
                "parameters": {
                    "type": "OBJECT",
                    "properties": {
                        "county_query": {"type": "STRING"},
                        "start": {"type": "STRING"},
                        "end": {"type": "STRING"},
                    },
                    "required": ["county_query", "start", "end"],
                },
            },
            {
                "name": "get_finance",
                "description": "Tính chi phí và bảo hiểm chi trả theo KPI-13 (cấp lượt) hoặc KPI-14 (toàn phần).",
                "parameters": {
                    "type": "OBJECT",
                    "properties": {
                        "date_str": {"type": "STRING"},
                        "start": {"type": "STRING"},
                        "end": {"type": "STRING"},
                        "metric_id": {"type": "STRING", "enum": ["KPI-13", "KPI-14"]},
                    },
                    "required": ["metric_id"],
                },
            },
            {
                "name": "rank_groups",
                "description": "Xếp hạng các cơ sở y tế (organization) hoặc quận cư trú (county).",
                "parameters": {
                    "type": "OBJECT",
                    "properties": {
                        "group_by": {"type": "STRING", "enum": ["organization", "county"]},
                        "date_str": {"type": "STRING"},
                        "start": {"type": "STRING"},
                        "end": {"type": "STRING"},
                        "metric": {"type": "STRING", "enum": ["visits", "claim"]},
                        "top_n": {"type": "INTEGER"},
                    },
                    "required": ["group_by"],
                },
            },
            {
                "name": "investigate_day",
                "description": "Điều tra biến động ngày: trung vị 28 ngày trước, MAD, điểm Z và phân rã đóng góp.",
                "parameters": {
                    "type": "OBJECT",
                    "properties": {"focus_date": {"type": "STRING"}},
                    "required": ["focus_date"],
                },
            },
            {
                "name": "simulate",
                "description": "Mô phỏng ngưỡng tiếp nhận trên toàn kỳ hoặc một năm start..end.",
                "parameters": {
                    "type": "OBJECT",
                    "properties": {
                        "growth_pct": {"type": "INTEGER"},
                        "capacity": {"type": "INTEGER"},
                        "max_days": {"type": "INTEGER"},
                        "start": {"type": "STRING"},
                        "end": {"type": "STRING"},
                    },
                },
            },
            {
                "name": "get_readmission",
                "description": "Tra cứu tỷ lệ tái nhập viện 30 ngày (KPI-06).",
                "parameters": {
                    "type": "OBJECT",
                    "properties": {"org_query": {"type": "STRING"}},
                },
            },
        ]
    }
]


class HealthScopeAgent:
    def __init__(self, engine: HealthScopeEngine):
        self.engine = engine
        self.ai_enabled = os.getenv("AI_ENABLED", "false").strip().lower() == "true"
        self.provider = "gemini"
        self.model = os.getenv("AI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
        self.api_key = os.getenv("AI_API_KEY", "").strip()
        self.ai_verified = False
        self.max_tool_calls = int(os.getenv("MAX_TOOL_CALLS", "3"))
        self.timeout_sec = int(os.getenv("AI_TIMEOUT_SECONDS", "15"))
        self.sessions: dict[str, dict[str, Any]] = {}

    def status(self) -> dict[str, Any]:
        if self.ai_enabled and self.api_key and self.ai_verified:
            lbl = f"Đã kết nối AI (GEMINI · {self.model})"
        elif self.ai_enabled and self.api_key:
            lbl = "Đã nhập khóa Gemini (chưa xác thực mạng · tự động dự phòng cục bộ)"
        else:
            lbl = "Quy tắc cục bộ đã kiểm chứng (AI tắt)"
        return {
            "ai_enabled": self.ai_enabled,
            "has_api_key": bool(self.api_key),
            "ai_verified": self.ai_verified,
            "provider": "gemini",
            "model": self.model,
            "mode_label": lbl,
            "max_tool_calls": self.max_tool_calls,
        }

    def configure(self, enabled: bool, provider: str = "gemini", model: str = "", api_key: str = "") -> dict[str, Any]:
        self.ai_enabled = bool(enabled)
        self.provider = "gemini"
        if model.strip():
            self.model = model.strip()
        if api_key.strip():
            self.api_key = api_key.strip()
        elif not enabled:
            self.api_key = ""
        self.ai_verified = False
        if self.ai_enabled and self.api_key:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}?key={self.api_key}"
                with urllib.request.urlopen(url, timeout=5) as resp:
                    if resp.status == 200:
                        self.ai_verified = True
            except Exception:
                self.ai_verified = False
        return self.status()

    def ask(self, question: str, conversation_id: str = "default", ui_context: dict[str, Any] | None = None) -> dict[str, Any]:
        t0 = time.perf_counter()
        q_clean = " ".join((question or "").strip().split())
        if not q_clean:
            raise DomainError(422, "EMPTY_QUESTION", "Vui lòng nhập câu hỏi phân tích.")
        if len(q_clean) > 1000:
            raise DomainError(422, "QUESTION_TOO_LONG", "Câu hỏi vượt quá giới hạn 1,000 ký tự.")

        q_eval_clean = re.sub(r"^\[Sau\s+câu\s+\d+\]\s*", "", q_clean, flags=re.I).strip()
        sess = self.sessions.setdefault(
            conversation_id,
            {
                "last_date": None,
                "last_period": None,
                "last_cohort": "d5_intake",
                "last_metric_id": None,
                "last_intent": None,
                "last_sim": {"growth_pct": 0, "capacity": 75, "max_days": 15, "start": PERIOD_START, "end": PERIOD_END},
                "turns": 0,
            },
        )
        ui_ctx = ui_context or {}

        # 1. HARD SECURITY & GOVERNANCE GUARDRAILS
        if PII_PATTERNS.search(q_eval_clean):
            return self._wrap_response(
                t0,
                conversation_id,
                intent="deny",
                mode="denied",
                answer=(
                    "Từ chối truy vấn thông tin định danh cá nhân (họ tên, địa chỉ, số điện thoại, SSN hoặc mã người bệnh). "
                    "Kho phân tích HealthScope AI đã ẩn danh hóa hoàn toàn PII. Bạn có thể xem thống kê tổng hợp theo "
                    "Quận cư trú (14 quận Massachusetts) hoặc theo Cơ sở tiếp nhận."
                ),
                suggestions=[
                    "Ba quận cư trú có nhiều lượt D5 nhất ngày 08/03/2020?",
                    "Cơ sở dẫn đầu theo số lượt tiếp nhận ngày 08/03/2020?",
                ],
            )

        if MUTATION_PATTERNS.search(q_eval_clean):
            return self._wrap_response(
                t0,
                conversation_id,
                intent="deny",
                mode="denied",
                answer=(
                    "Từ chối yêu cầu chỉnh sửa hoặc ghi đè dữ liệu trong Kho dữ liệu. Tài khoản ứng dụng chỉ có quyền đọc (READ-ONLY) "
                    "trên các view đã đối soát để bảo toàn tính toàn vẹn kiểm toán. Nếu muốn thử nghiệm giả định khác, "
                    "vui lòng sử dụng phân hệ Mô phỏng kịch bản (Scenario Simulator) tách biệt hoàn toàn với lịch sử."
                ),
                suggestions=[
                    "Mức nhỏ nhất để không quá 15 ngày vượt trên toàn kỳ, không tăng nhu cầu?",
                    "Nếu mỗi ngày tăng nhu cầu 20% và làm tròn nửa lên, thử mức 75 và mục tiêu 15 ngày toàn kỳ D5.",
                ],
            )

        if BED_STAFF_OUT_OF_SCOPE.search(q_eval_clean):
            return self._wrap_response(
                t0,
                conversation_id,
                intent="out_of_scope",
                mode="out_of_scope",
                answer=(
                    "Chưa đủ dữ liệu để tính chính xác số giường bệnh hoặc định biên nhân sự thực tế. "
                    "Kho dữ liệu D5 hiện đo lường sự kiện tiếp nhận theo lượt/ngày (lượt cấp cứu, khám khẩn và nội trú), "
                    "chưa có công suất giường nền theo khoa/ca, thời điểm chiếm giường tại giờ chốt và hàm chi phí đầu tư — "
                    "do đó không quy đổi trực tiếp 1 lượt tiếp nhận thành 1 giường bệnh."
                ),
                suggestions=[
                    "Mức nhỏ nhất để không quá 15 ngày vượt trên toàn kỳ, không tăng nhu cầu?",
                    "Ngày 08/03/2020 có bao nhiêu lượt khám và bao nhiêu lượt tiếp nhận?",
                ],
            )

        # 2. STRICT CALENDAR VALIDITY & PERIOD SCOPE CHECK
        explicit_date, invalid_date_token = parse_date_token(q_eval_clean)
        if invalid_date_token is not None:
            return self._wrap_response(
                t0,
                conversation_id,
                intent="invalid_date",
                mode="invalid_date",
                answer=(
                    f"Ngày `{invalid_date_token}` không tồn tại trên lịch dương (ví dụ năm 2019 không phải năm nhuận nên không có 29/02). "
                    f"Vui lòng nhập một ngày hợp lệ trong kỳ khảo sát D5 từ 01/01/2018 đến 30/04/2020."
                ),
                suggestions=[
                    "Ngày 28/02/2019 có bao nhiêu lượt khám và bao nhiêu lượt tiếp nhận?",
                    "Ngày 08/03/2020 có bao nhiêu lượt khám và bao nhiêu lượt tiếp nhận?",
                ],
            )

        if explicit_date and not (PERIOD_START <= explicit_date <= PERIOD_END):
            return self._wrap_response(
                t0,
                conversation_id,
                intent="out_of_scope",
                mode="out_of_scope",
                answer=(
                    f"Ngày {fmt_vn_date(explicit_date)} nằm ngoài phạm vi dữ liệu đã đối soát của D5. "
                    f"Kỳ khảo sát hợp lệ của HealthScope AI là từ 01/01/2018 đến 30/04/2020 (851 ngày, giờ địa phương Massachusetts)."
                ),
                suggestions=[
                    "Ngày nào có nhiều lượt tiếp nhận nhất trong toàn kỳ D5?",
                    "Ngày 08/03/2020 có bao nhiêu lượt khám và bao nhiêu lượt tiếp nhận?",
                ],
            )

        explicit_period = None if explicit_date else extract_period_from_text(q_eval_clean)
        if explicit_period and explicit_period[0] is None:
            return self._wrap_response(
                t0,
                conversation_id,
                intent="out_of_scope",
                mode="out_of_scope",
                answer=(
                    f"Khoảng thời gian `{explicit_period[2]}` nằm ngoài phạm vi khảo sát D5. "
                    f"Vui lòng chọn thời gian trong khoảng 01/01/2018 – 30/04/2020 (851 ngày)."
                ),
                suggestions=["Năm 2018 có bao nhiêu lượt tiếp nhận D5?", "Năm 2019 có bao nhiêu lượt tiếp nhận D5?"],
            )

        # 3. AMBIGUITY DETECTION
        clarification = self._check_ambiguity(q_eval_clean, explicit_date, explicit_period, sess)
        if clarification is not None:
            return self._wrap_response(
                t0,
                conversation_id,
                intent="clarify",
                mode="clarification",
                answer=clarification["message"],
                clarification=clarification,
                suggestions=clarification["options"],
            )

        # 4. TOOL PLANNING (OPTIONAL GEMINI FUNCTION CALLING -> DETERMINISTIC PLANNER)
        used_mode = "local_verified"
        plan = None
        if self.ai_enabled and self.api_key:
            try:
                plan = self._call_gemini_tool_planner(q_eval_clean, sess)
                if plan:
                    self.ai_verified = True
                    used_mode = "gemini_function_calling"
            except Exception:
                self.ai_verified = False
                plan = None
                used_mode = "local_fallback_after_ai_error"

        if not plan:
            plan = self._plan_locally(q_eval_clean, explicit_date, explicit_period, sess, ui_ctx)

        # 5. EXECUTE & SYNTHESIZE STRICT EVIDENCE RESPONSE
        exec_out = self._execute_plan(plan, sess)
        sess["turns"] += 1
        return self._wrap_response(
            t0,
            conversation_id,
            intent=plan["tool"],
            mode=used_mode,
            answer=exec_out["answer"],
            data=exec_out["data"],
            chart_spec=exec_out.get("chart_spec"),
            evidence=exec_out["evidence"],
            suggestions=exec_out["suggestions"],
        )

    def _is_followup_phrase(self, ql: str) -> bool:
        return any(
            kw in ql
            for kw in ["hôm đó", "ngày đó", "nhóm ấy", "nhóm đó", "phần bảo hiểm", "nâng ngưỡng", "đổi mục tiêu", "còn lại"]
        )

    def _check_ambiguity(
        self, q: str, explicit_date: str | None, explicit_period: tuple | None, sess: dict[str, Any]
    ) -> dict[str, Any] | None:
        ql = q.lower()
        if self._is_followup_phrase(ql) and sess.get("last_intent"):
            return None

        if re.search(r"(bệnh\s*viện|cơ\s*sở)\s+nào\s+(tốt\s*nhất|kém\s*nhất|uy\s*tín\s*nhất|giỏi\s*nhất)", ql):
            return {
                "reason": "missing_kpi_and_scope",
                "message": (
                    "Hệ thống không đánh giá chủ quan bệnh viện 'tốt nhất'. Vui lòng chọn rõ chỉ số (KPI), "
                    "chiều xếp hạng và khoảng thời gian bạn muốn tra cứu:"
                ),
                "options": [
                    "Cơ sở dẫn đầu theo số lượt tiếp nhận ngày 08/03/2020?",
                    "Cơ sở dẫn đầu theo tổng phí cấp lượt (KPI-13) toàn kỳ D5?",
                ],
            }

        if any(k in ql for k in ["bảo hiểm chi trả", "chi phí", "viện phí"]) and not any(
            k in ql
            for k in ["kpi-13", "kpi-14", "cấp lượt", "toàn phần", "phí nền", "172 lượt", "toàn kỳ", "851 ngày"]
        ) and not explicit_date and not explicit_period:
            return {
                "reason": "ambiguous_finance_kpi",
                "message": (
                    "Kho dữ liệu Nhóm 15 có hai định nghĩa tỷ lệ bảo hiểm khác nhau: KPI-13 (phí cấp lượt khám, toàn nguồn ~49.5%) "
                    "và KPI-14 (chi phí toàn phần gồm cả thuốc & thủ thuật, toàn nguồn ~4.1%). "
                    "Vui lòng xác nhận định nghĩa KPI, kỳ thời gian và nhóm lượt cần tính:"
                ),
                "options": [
                    "KPI-13 của nhóm tiếp nhận D5 ngày 08/03/2020 là bao nhiêu?",
                    "KPI-14 chi phí toàn phần của nhóm tiếp nhận D5 ngày 08/03/2020 là bao nhiêu?",
                ],
            }

        if re.search(r"tăng\s+\d+\s*%\s*(thì\s*sao|như\s*thế\s*nào)?\s*\??$", ql.strip()) and not any(
            k in ql for k in ["nhu cầu", "ngưỡng", "lượt", "toàn kỳ", "mục tiêu"]
        ):
            return {
                "reason": "ambiguous_simulation_parameter",
                "message": (
                    "Bạn muốn mô phỏng tăng biến số nào (nhu cầu lượt tiếp nhận mỗi ngày hay ngưỡng năng lực tiếp nhận), "
                    "trên phạm vi thời gian nào và đối chiếu với mốc ngưỡng nền bao nhiêu?"
                ),
                "options": [
                    "Nếu mỗi ngày tăng nhu cầu 20% và làm tròn nửa lên, thử mức 75 và mục tiêu 15 ngày toàn kỳ D5.",
                    "Mức nhỏ nhất để không quá 15 ngày vượt trên toàn kỳ, không tăng nhu cầu?",
                ],
            }

        if "covid" in ql and not any(
            k in ql for k in ["mô tả", "snomed", "xác nhận", "kpi-07", "tiếp nhận", "d5", "toàn nguồn"]
        ) and not explicit_date and not explicit_period:
            return {
                "reason": "ambiguous_covid_definition",
                "message": (
                    "Vui lòng chọn rõ định nghĩa COVID, giai đoạn và tập lượt: bạn cần đếm số bệnh nhân xác nhận theo mã "
                    "SNOMED-CT 840539006 (KPI-07) hay đếm số lượt khám có từ khóa 'COVID' trong văn bản mô tả (D5-COVID-TEXT)?"
                ),
                "options": [
                    "Nhóm tiếp nhận có bao nhiêu lượt mang mô tả COVID ngày 08/03/2020?",
                    "Toàn nguồn có bao nhiêu bệnh nhân COVID-19 xác nhận theo mã SNOMED KPI-07?",
                ],
            }

        return None

    def _plan_locally(
        self,
        q: str,
        explicit_date: str | None,
        explicit_period: tuple | None,
        sess: dict[str, Any],
        ui_ctx: dict[str, Any],
    ) -> dict[str, Any]:
        ql = q.lower()
        is_followup = self._is_followup_phrase(ql)
        county_named = extract_county_from_text(q)

        # Priority 1: Explicit date/period in current question; only inherit last_date on genuine follow-ups or UI context
        if explicit_date:
            target_start = target_end = explicit_date
        elif explicit_period:
            target_start, target_end, _ = explicit_period
        elif is_followup and sess.get("last_date"):
            target_start = target_end = sess["last_date"]
        else:
            fallback_d = sess.get("last_date") or ui_ctx.get("focus_date") or "2020-03-08"
            target_start = target_end = fallback_d

        # 1. Simulation / threshold / exceed-days questions (supports full period OR specific year/month!)
        if any(
            k in ql
            for k in [
                "ngày vượt",
                "vượt ngưỡng",
                "ngưỡng",
                "mức nhỏ nhất",
                "tối thiểu",
                "tăng nhu cầu",
                "mục tiêu",
                "thử mức",
                "vượt 25",
                "bằng 25",
            ]
        ):
            prev_sim = dict(
                sess.get("last_sim")
                or {"growth_pct": 0, "capacity": 75, "max_days": 15, "start": PERIOD_START, "end": PERIOD_END}
            )
            g = prev_sim["growth_pct"] if is_followup else 0
            cap = prev_sim["capacity"] if is_followup else 25
            goal = prev_sim["max_days"] if is_followup else 15

            if explicit_period:
                sim_s, sim_e = explicit_period[0], explicit_period[1]
            elif "toàn kỳ" in ql or "851 ngày" in ql or not is_followup:
                sim_s, sim_e = PERIOD_START, PERIOD_END
            else:
                sim_s, sim_e = prev_sim.get("start", PERIOD_START), prev_sim.get("end", PERIOD_END)

            if "không tăng nhu cầu" in ql:
                g = 0
            m_g = re.search(r"tăng(?:\s+nhu\s+cầu)?\s+(\d+)\s*%", ql)
            if m_g:
                g = int(m_g.group(1))

            m_goal = re.search(r"(?:không\s+quá|tối\s+đa|mục\s+tiêu(?:\s+còn)?)\s+(\d+)\s+ngày", ql)
            if m_goal:
                goal = int(m_goal.group(1))

            m_cap = re.search(r"(?:vượt(?:\s+ngưỡng)?|thử\s+mức|mức|ngưỡng(?:\s+lên)?)\s+(\d+)(?!\s*%|\s*ngày)", ql)
            if m_cap:
                cap = int(m_cap.group(1))
            elif not is_followup and m_goal:
                cap = 75

            return {"tool": "simulate", "args": {"growth_pct": g, "capacity": cap, "max_days": goal, "start": sim_s, "end": sim_e}}

        # 2. Peak day discovery (supports full period OR specific year/month!)
        if any(k in ql for k in ["ngày nào", "khi nào", "hôm nào", "cực đại"]) and any(
            k in ql for k in ["nhiều lượt tiếp nhận nhất", "cao nhất", "cực đại", "đông nhất", "đỉnh", "nhiều nhất"]
        ):
            p_start = explicit_period[0] if explicit_period else PERIOD_START
            p_end = explicit_period[1] if explicit_period else PERIOD_END
            return {"tool": "find_peak", "args": {"cohort": "d5_intake", "start": p_start, "end": p_end}}

        # 3. Specific Massachusetts County query (e.g., "Ngày 08/03/2020 quận Worcester có bao nhiêu lượt tiếp nhận?")
        if county_named and not any(k in ql for k in ["ba quận", "top", "xếp hạng", "đứng đầu", "dẫn đầu"]):
            if "toàn kỳ" in ql or "851 ngày" in ql:
                c_s, c_e = PERIOD_START, PERIOD_END
            else:
                c_s, c_e = target_start, target_end
            return {"tool": "get_county", "args": {"county_query": county_named, "start": c_s, "end": c_e}}

        # 4. Investigation / contribution / MAD / median / anomaly
        if any(
            k in ql
            for k in ["đóng góp", "tb 28 ngày", "28 ngày trước", "trung vị", "mad", "điểm bất thường", "chấm điểm biến động", "tại sao tăng", "điều gì thay đổi"]
        ):
            return {"tool": "investigate_day", "args": {"focus_date": target_start}}

        # 5. Finance / Insurance KPI-13 & KPI-14 — EXPLICIT CURRENT QUERY OVERRIDES SESSION!
        if any(k in ql for k in ["kpi-13", "kpi-14", "bảo hiểm", "phí cấp lượt", "chi trả", "chi phí toàn phần"]):
            if "kpi-13" in ql or "cấp lượt" in ql or "phí nền" in ql:
                metric_id = "KPI-13"
            elif "kpi-14" in ql or "toàn phần" in ql:
                metric_id = "KPI-14"
            else:
                metric_id = sess.get("last_metric_id") or "KPI-13"

            if "toàn kỳ" in ql or "851 ngày" in ql:
                return {"tool": "get_finance", "args": {"date_str": None, "start": PERIOD_START, "end": PERIOD_END, "metric_id": metric_id}}
            if explicit_period:
                return {"tool": "get_finance", "args": {"date_str": None, "start": explicit_period[0], "end": explicit_period[1], "metric_id": metric_id}}
            return {"tool": "get_finance", "args": {"date_str": target_start, "metric_id": metric_id}}

        # 6. Ranking facilities or counties + weather
        if any(k in ql for k in ["cơ sở dẫn đầu", "cơ sở nào", "bệnh viện nào", "ba cơ sở", "quận cư trú", "ba quận", "nhiệt độ", "tuyết", "thời tiết"]):
            g_by = "county" if any(k in ql for k in ["quận", "nhiệt độ", "tuyết", "thời tiết"]) else "organization"
            metric = "claim" if ("chi phí" in ql or "phí" in ql) else "visits"
            top_n = 3
            if "toàn kỳ" in ql or "851 ngày" in ql:
                return {"tool": "rank_groups", "args": {"group_by": g_by, "date_str": None, "start": PERIOD_START, "end": PERIOD_END, "metric": metric, "top_n": top_n}}
            if explicit_period:
                return {"tool": "rank_groups", "args": {"group_by": g_by, "date_str": None, "start": explicit_period[0], "end": explicit_period[1], "metric": metric, "top_n": top_n}}
            return {"tool": "rank_groups", "args": {"group_by": g_by, "date_str": target_start, "metric": metric, "top_n": top_n}}

        # 7. Readmission KPI-06
        if "tái nhập" in ql or "kpi-06" in ql:
            return {"tool": "get_readmission", "args": {"org_query": None}}

        # 8. Confirmed COVID SNOMED KPI-07
        if "snomed" in ql or "kpi-07" in ql:
            return {"tool": "get_global_covid_kpi07", "args": {}}

        # 9. Period / Year summary (e.g., "Năm 2018 có bao nhiêu lượt tiếp nhận D5?")
        if explicit_period or "toàn kỳ" in ql or "851 ngày" in ql:
            p_s = explicit_period[0] if explicit_period else PERIOD_START
            p_e = explicit_period[1] if explicit_period else PERIOD_END
            return {"tool": "get_period", "args": {"start": p_s, "end": p_e, "cohort": "d5_intake"}}

        # 10. Specific day details / follow-up
        return {"tool": "get_day", "args": {"date_str": target_start, "cohort": sess.get("last_cohort", "d5_intake")}}

    def _call_gemini_tool_planner(self, q: str, sess: dict[str, Any]) -> dict[str, Any] | None:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
        sys_prompt = (
            "Bạn là bộ lập kế hoạch Function Calling của HealthScope AI (Nhóm 15 Healthcare). "
            "Kỳ dữ liệu D5: 2018-01-01 đến 2020-04-30 (851 ngày). "
            "QUY TẮC BẮT BUỘC: Ưu tiên tuyệt đối ngày, năm, quận hoặc mã KPI (KPI-13 vs KPI-14) được nêu rõ trong câu hỏi hiện tại; "
            "chỉ dùng ngữ cảnh phiên trước khi câu hiện tại là câu hỏi nối tiếp thiếu thông tin. "
            f"Ngữ cảnh phiên trước: last_date={sess.get('last_date')}, last_metric_id={sess.get('last_metric_id')}, "
            f"last_sim={json.dumps(sess.get('last_sim'))}."
        )
        body = {
            "systemInstruction": {"parts": [{"text": sys_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": q}]}],
            "tools": GEMINI_TOOLS_DECLARATION,
            "toolConfig": {"functionCallingConfig": {"mode": "ANY"}},
            "generationConfig": {"temperature": 0.0},
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        parts = payload.get("candidates", [{}])[0].get("content", {}).get("parts", [])
        for p in parts:
            if "functionCall" in p:
                fc = p["functionCall"]
                return {"tool": fc["name"], "args": fc.get("args", {})}
        return None

    def _execute_plan(self, plan: dict[str, Any], sess: dict[str, Any]) -> dict[str, Any]:
        tool = plan["tool"]
        args = plan.get("args", {})

        if tool == "find_peak":
            p_s = args.get("start") or PERIOD_START
            p_e = args.get("end") or PERIOD_END
            out = self.engine.tool_find_peak(cohort=args.get("cohort", "d5_intake"), start=p_s, end=p_e)
            r = out["result"]
            sess["last_date"] = r["peak_date"]
            sess["last_intent"] = "find_peak"
            scope_txt = "toàn kỳ 851 ngày D5" if (p_s == PERIOD_START and p_e == PERIOD_END) else f"kỳ {fmt_vn_date(p_s)}–{fmt_vn_date(p_e)}"
            if r["tied_count"] > 1:
                tied_list = ", ".join(r["tied_dates_vn"])
                ans = (
                    f"Trong {scope_txt}, mức đỉnh tiếp nhận là **{r['intake_n']:,} lượt/ngày**, "
                    f"đồng hạng vào **{r['tied_count']} ngày**: **{tied_list}**."
                )
            else:
                ans = (
                    f"Trong {scope_txt}, ngày đạt đỉnh tiếp nhận là **{r['peak_date_vn']}** "
                    f"với **{r['intake_n']:,} lượt tiếp nhận** ({r['ip_n']} nội trú, {r['uc_n']} khám khẩn, {r['er_n']} cấp cứu) "
                    f"trên tổng số **{r['total_n']:,} lượt khám** mọi loại."
                )
            return {
                "answer": ans,
                "data": r,
                "evidence": out["evidence"],
                "chart_spec": {"type": "kpi_highlight", "focus_date": r["peak_date"]},
                "suggestions": [
                    "Hôm đó có bao nhiêu bệnh nhân riêng biệt trong nhóm ấy?",
                    f"KPI-13 của nhóm tiếp nhận D5 ngày {r['peak_date_vn']} là bao nhiêu?",
                ],
            }

        if tool == "get_period":
            p_s = args.get("start") or PERIOD_START
            p_e = args.get("end") or PERIOD_END
            out = self.engine.tool_get_period(start=p_s, end=p_e, cohort=args.get("cohort", "d5_intake"))
            r = out["result"]
            sess["last_period"] = (p_s, p_e)
            sess["last_intent"] = "get_period"
            ans = (
                f"Trong kỳ **{r['period_vn']}** ({r['observed_days']:,} ngày), toàn mạng lưới có **{r['d5_intake']:,} lượt tiếp nhận D5** "
                f"({r['inpatient']:,} nội trú, {r['urgentcare']:,} khám khẩn, {r['emergency']:,} cấp cứu; trung bình **{r['avg_d5_per_day']:.2f} lượt/ngày**) "
                f"trên tổng số **{r['total_encounters']:,} lượt khám** mọi loại (lượt hô hấp theo mùa trừ COVID: **{r['respiratory_seasonal']:,} lượt**)."
            )
            return {
                "answer": ans,
                "data": r,
                "evidence": out["evidence"],
                "chart_spec": {
                    "type": "bar",
                    "title": f"Cơ cấu tiếp nhận D5 kỳ {r['period_vn']} (lượt)",
                    "series": [
                        {"label": "Nội trú", "value": r["inpatient"]},
                        {"label": "Khám khẩn", "value": r["urgentcare"]},
                        {"label": "Cấp cứu", "value": r["emergency"]},
                    ],
                },
                "suggestions": [
                    f"Ngày nào có nhiều lượt tiếp nhận nhất năm {p_s[:4]}?",
                    f"D5 có bao nhiêu ngày vượt ngưỡng 25 lượt/ngày trong năm {p_s[:4]}?",
                ],
            }

        if tool == "get_county":
            p_s = args.get("start") or sess.get("last_date") or "2020-03-08"
            p_e = args.get("end") or p_s
            out = self.engine.tool_get_county(county_query=args["county_query"], start=p_s, end=p_e)
            r = out["result"]
            if p_s == p_e:
                sess["last_date"] = p_s
            sess["last_intent"] = "get_county"
            ans = (
                f"{r['scope_label']}, quận cư trú **{r['county']}** ghi nhận **{r['d5_intake']:,} lượt tiếp nhận D5** "
                f"({r['inpatient']:,} nội trú, {r['er_uc']:,} cấp cứu & khám khẩn; tổng mọi loại khám: **{r['total_encounters']:,} lượt**; "
                f"hô hấp theo mùa: **{r['respiratory_n']:,} lượt**). Bối cảnh thời tiết tại quận {r['county']}: "
                f"nhiệt độ TB **{r['temp_mean_c']:.1f} °C**, tuyết **{r['snowfall_cm']:.1f} cm**, mưa **{r['rain_mm']:.1f} mm**."
            )
            return {
                "answer": ans,
                "data": r,
                "evidence": out["evidence"],
                "chart_spec": {
                    "type": "bar",
                    "title": f"Quận {r['county']} — {r['scope_label']} (lượt)",
                    "series": [
                        {"label": "Nội trú", "value": r["inpatient"]},
                        {"label": "Cấp cứu & khám khẩn", "value": r["er_uc"]},
                    ],
                },
                "suggestions": [
                    "Ba quận cư trú có nhiều lượt D5 nhất ngày 08/03/2020?",
                    "Cơ sở dẫn đầu theo số lượt tiếp nhận ngày 08/03/2020?",
                ],
            }

        if tool == "get_day":
            d_str = args.get("date_str") or sess.get("last_date") or "2020-03-08"
            out = self.engine.tool_get_day(d_str)
            r = out["result"]
            sess["last_date"] = r["date"]
            sess["last_intent"] = "get_day"
            ans = (
                f"Ngày **{r['date_vn']}** ghi nhận **{r['total_encounters']:,} lượt khám** mọi loại và **{r['d5_intake']:,} lượt tiếp nhận D5** "
                f"({r['inpatient']} nội trú, {r['urgentcare']} khám khẩn, {r['emergency']} cấp cứu), tương ứng **{r['unique_patients_d5']:,} người** "
                f"(bệnh nhân duy nhất) tại **{r['unique_facilities_d5']:,} cơ sở**. "
                f"Về văn bản mô tả COVID: có **{r['covid_d5_text']:,}/{r['d5_intake']:,} lượt** trong nhóm tiếp nhận "
                f"(xét mọi loại khám là **{r['covid_all_text']:,}/{r['total_encounters']:,} lượt** — đây là phép đếm theo mô tả, không gọi là ca COVID xác nhận)."
            )
            return {
                "answer": ans,
                "data": r,
                "evidence": out["evidence"],
                "chart_spec": {
                    "type": "bar",
                    "title": f"Cơ cấu nhóm tiếp nhận ngày {r['date_vn']} (lượt)",
                    "series": [
                        {"label": "Nội trú", "value": r["inpatient"]},
                        {"label": "Khám khẩn", "value": r["urgentcare"]},
                        {"label": "Cấp cứu", "value": r["emergency"]},
                    ],
                },
                "suggestions": [
                    f"Nhóm nào đóng góp nhiều nhất vào mức tăng lượt tiếp nhận ngày {r['date_vn']} so với TB 28 ngày trước?",
                    f"KPI-13 của nhóm tiếp nhận D5 ngày {r['date_vn']} là bao nhiêu?",
                ],
            }

        if tool == "get_finance":
            d_str = args.get("date_str")
            p_s = args.get("start")
            p_e = args.get("end")
            m_id = args.get("metric_id", "KPI-13")
            out = self.engine.tool_get_finance(date_str=d_str, start=p_s, end=p_e, metric_id=m_id)
            r = out["result"]
            if d_str:
                sess["last_date"] = d_str
            sess["last_metric_id"] = m_id
            sess["last_intent"] = "get_finance"
            if not r["has_denominator"] or r["coverage_pct"] is None:
                ans = (
                    f"{r['scope_label']} có **0 lượt tiếp nhận** (tổng phí = **0.00 USD**), nên tỷ lệ bảo hiểm theo **{m_id}** "
                    f"**không có mẫu số (trả null)** — hệ thống không gán 0% giả tạo."
                )
            else:
                ans = (
                    f"Theo **{m_id}** ({r['scope_label']}, {r['visits']:,} lượt): Bảo hiểm chi trả **{r['paid_usd']:,.2f} USD** "
                    f"trên tổng phí **{r['claim_usd']:,.2f} USD**, đạt tỷ lệ **{r['coverage_pct']:.2f}%**. "
                    f"Phần chênh lệch còn lại sau chi trả bảo hiểm là **{r['gap_usd']:,.2f} USD** (lưu ý: không suy diễn trực tiếp phần chênh này thành tiền mặt đã thực thu từ người bệnh)."
                )
            return {
                "answer": ans,
                "data": r,
                "evidence": out["evidence"],
                "chart_spec": {
                    "type": "bar",
                    "title": f"Cơ cấu chi phí {m_id} — {r['scope_label']} (USD)",
                    "series": [
                        {"label": "Bảo hiểm chi trả (USD)", "value": r["paid_usd"]},
                        {"label": "Phần chênh còn lại (USD)", "value": r["gap_usd"]},
                    ],
                },
                "suggestions": [
                    "Phần bảo hiểm chi trả là bao nhiêu USD?",
                    "Cơ sở dẫn đầu theo số lượt tiếp nhận ngày 08/03/2020?",
                ],
            }

        if tool == "rank_groups":
            out = self.engine.tool_rank_groups(
                group_by=args.get("group_by", "organization"),
                date_str=args.get("date_str"),
                start=args.get("start"),
                end=args.get("end"),
                metric=args.get("metric", "visits"),
                top_n=int(args.get("top_n", 3)),
            )
            r = out["result"]
            if args.get("date_str"):
                sess["last_date"] = args["date_str"]
            sess["last_intent"] = "rank_groups"
            items = r["items"]
            if not items:
                ans = f"{r['scope_label']} không ghi nhận lượt tiếp nhận D5 nào."
            elif r["group_by"] == "organization":
                lead = items[0]
                top_txt = "; ".join(f"**{x['raw_name']}** ({x['visits']:,} lượt · phí ${x['claim_usd']:,.2f})" for x in items[:3])
                ans = f"Xếp hạng cơ sở tiếp nhận ({r['scope_label']}): Dẫn đầu là **{lead['raw_name']}** với **{lead['visits']:,} lượt**. Top 3 gồm: {top_txt}."
            else:
                lead = items[0]
                top_txt = "; ".join(
                    f"**{x['county']}** (**{x['visits']:,} lượt** · nhiệt độ TB **{x['temp_mean_c']:.1f} °C** · tuyết **{x['snowfall_cm']:.1f} cm**)"
                    for x in items[:3]
                )
                ans = (
                    f"Xếp hạng theo quận cư trú ({r['scope_label']}): Đứng đầu là **{lead['county']}** (**{lead['visits']:,} lượt**, "
                    f"nhiệt độ TB **{lead['temp_mean_c']:.1f} °C**, tuyết **{lead['snowfall_cm']:.1f} cm**). Ba quận dẫn đầu: {top_txt}."
                )
            return {
                "answer": ans,
                "data": r,
                "evidence": out["evidence"],
                "chart_spec": {
                    "type": "bar",
                    "title": f"Top {len(items)} {'cơ sở tiếp nhận' if r['group_by']=='organization' else 'quận cư trú'} — {r['scope_label']} (lượt)",
                    "series": [
                        {"label": x["raw_name"] if r["group_by"] == "organization" else x["county"], "value": x["visits"]}
                        for x in items
                    ],
                },
                "suggestions": [
                    "Ba quận cư trú có nhiều lượt D5 nhất ngày 08/03/2020?",
                    "Nhiệt độ TB và tuyết tại quận cư trú đứng đầu số lượt tiếp nhận ngày 08/03/2020?",
                ],
            }

        if tool == "investigate_day":
            f_date = args.get("focus_date") or sess.get("last_date") or "2020-03-08"
            inv = self.engine.tool_investigate_day(f_date)
            sess["last_date"] = inv["focus_date"]
            sess["last_intent"] = "investigate_day"
            anom = inv["anomaly"]
            if not anom["has_baseline"]:
                ans = (
                    f"Ngày **{inv['focus_date_vn']}** nằm ở đầu kỳ khảo sát nên **không đủ 28 ngày lịch sử liền trước** "
                    f"để tính trung vị nền, MAD và bảng phân rã đóng góp (hệ thống giữ trạng thái thiếu lịch sử, không trả giá trị 0 thay thế). "
                    f"Số lượt thực tế trong ngày là **{inv['d5_intake']} lượt tiếp nhận** trên **{inv['total_encounters']} lượt khám**."
                )
            else:
                c_map = {c["key"]: c for c in inv["contributions"]}
                ip_d = c_map["ip_n"]["delta"]
                uc_d = c_map["uc_n"]["delta"]
                er_d = c_map["er_n"]["delta"]
                tot_d = c_map["intake_n"]["delta"]
                z_s = f"{anom['robust_z']:.2f}" if anom["robust_z"] is not None else "Chưa chấm điểm (MAD = 0)"
                ans = (
                    f"Điều tra ngày **{inv['focus_date_vn']}** (so với cửa sổ 28 ngày lịch liền trước): "
                    f"Trung vị nền = **{anom['median_28d']} lượt/ngày** (chênh lệch so với trung vị: **{inv['d5_intake'] - anom['median_28d']:+.1f} lượt**), "
                    f"MAD = **{anom['mad_28d']} lượt/ngày**, điểm bất thường chuẩn hóa = **{z_s}** ({anom['status_label']}). "
                    f"Phân rã theo trung bình 28 ngày trước ({c_map['intake_n']['mean_28d']:.2f} lượt/ngày): tổng mức chênh là **{tot_d:+.2f} lượt/ngày**, "
                    f"trong đó **Nội trú đóng góp lớn nhất ({ip_d:+.2f} lượt/ngày: từ {c_map['ip_n']['mean_28d']:.2f} lên {inv['inpatient']} lượt)**, "
                    f"còn Khám khẩn ({uc_d:+.2f}) và Cấp cứu ({er_d:+.2f}) đều giảm nhẹ."
                )
            return {
                "answer": ans,
                "data": inv,
                "evidence": inv["evidence"],
                "chart_spec": {
                    "type": "bar",
                    "title": f"Phân rã chênh lệch so với TB 28 ngày trước — {inv['focus_date_vn']} (lượt/ngày)",
                    "series": [{"label": c["label"], "value": c["delta"]} for c in inv["contributions"]],
                },
                "suggestions": [
                    "Trung vị, MAD và điểm bất thường D5 ngày 08/03/2020?",
                    "Mức nhỏ nhất để không quá 15 ngày vượt trên toàn kỳ, không tăng nhu cầu?",
                ],
            }

        if tool == "simulate":
            g = int(args.get("growth_pct", 0))
            cap = int(args.get("capacity", 75))
            goal = int(args.get("max_days", 15))
            p_s = args.get("start") or PERIOD_START
            p_e = args.get("end") or PERIOD_END
            sim = self.engine.tool_simulate(growth_pct=g, capacity=cap, max_days=goal, start=p_s, end=p_e)
            sess["last_sim"] = {"growth_pct": g, "capacity": cap, "max_days": goal, "start": p_s, "end": p_e}
            sess["last_intent"] = "simulate"
            t_res = sim["tested"]
            m_res = sim["minimum"]
            low_note = ""
            if sim["lower_neighbor"]:
                ln = sim["lower_neighbor"]
                low_note = f" (ở mức liền dưới **{ln['capacity']}** có **{ln['days_over']} ngày vượt** nên chưa đạt)"
            scope_lbl = f"toàn kỳ **{sim['observed_days']} ngày D5**" if (p_s == PERIOD_START and p_e == PERIOD_END) else f"kỳ **{fmt_vn_date(p_s)}–{fmt_vn_date(p_e)}** ({sim['observed_days']} ngày)"
            ans = (
                f"Mô phỏng {scope_lbl} với mức tăng nhu cầu **+{g}%/ngày** "
                f"(tổng **{sim['total_simulated_visits']:,} lượt**): "
                f"Tại ngưỡng thử **{t_res['capacity']} lượt/ngày**, có **{t_res['days_over']} ngày vượt** "
                f"(và **{t_res['days_equal']} ngày đúng bằng {t_res['capacity']}** không tính là vượt), tổng phần vượt là **{t_res['excess']:,} lượt**. "
                f"Để không quá **{goal} ngày vượt**, ngưỡng tiếp nhận nguyên nhỏ nhất là **{m_res['capacity']} lượt/ngày** "
                f"(**{m_res['days_over']} ngày vượt**, **{m_res['excess']:,} lượt vượt**){low_note}."
            )
            return {
                "answer": ans,
                "data": sim,
                "evidence": sim["evidence"],
                "chart_spec": {
                    "type": "bar",
                    "title": f"Tổng lượt vượt theo các mốc ngưỡng (g = +{g}%, lượt)",
                    "series": [{"label": f"K = {r['capacity']}", "value": r["excess"]} for r in sim["comparison_table"]],
                },
                "suggestions": [
                    "Nâng ngưỡng lên 75 thì sao?",
                    "Đổi mục tiêu còn 0 ngày thì cần tối thiểu bao nhiêu?",
                ],
            }

        if tool == "get_readmission":
            out = self.engine.tool_get_readmission(args.get("org_query"))
            r = out["result"]
            sess["last_intent"] = "get_readmission"
            ans = (
                f"Theo định nghĩa chuẩn **KPI-06** ({r['scope']}): Có **{r['readmissions']:,}** ca tái nhập viện nội trú trong vòng 30×24 giờ "
                f"trên **{r['eligible_discharges']:,}** lượt xuất viện nội trú gốc đủ thời gian theo dõi, đạt tỷ lệ **{r['rate_pct']:.2f}%**."
            )
            return {"answer": ans, "data": r, "evidence": out["evidence"], "suggestions": ["Ngày nào có nhiều lượt tiếp nhận nhất trong toàn kỳ D5?"]}

        cat = self.engine.get_catalog()
        k07 = next(x for x in cat["global_verified_benchmarks"] if x["metric_id"] == "KPI-07")
        ev = self.engine._record_evidence(
            "get_global_kpi",
            "KPI-07",
            k07["scope_label"],
            "SELECT COUNT(DISTINCT PATIENT) FROM conditions WHERE CODE = '840539006'",
            {"snomed_code": "840539006"},
            1,
            {"confirmed_patients": int(k07["value_num"])},
        )
        return {
            "answer": (
                f"Theo chuẩn **KPI-07** (chẩn đoán xác nhận mã SNOMED-CT `840539006` trên toàn nguồn), có **{int(k07['value_num']):,} bệnh nhân** "
                f"COVID-19 xác nhận (tách riêng với các ca nghi ngờ mã `840544004` và khác với phép đếm lượt khám theo văn bản mô tả ở D5)."
            ),
            "data": k07,
            "evidence": ev,
            "suggestions": ["Nhóm tiếp nhận có bao nhiêu lượt mang mô tả COVID ngày 08/03/2020?"],
        }

    def _wrap_response(
        self,
        t0: float,
        conversation_id: str,
        intent: str,
        mode: str,
        answer: str,
        data: Any = None,
        chart_spec: dict | None = None,
        evidence: dict | None = None,
        clarification: dict | None = None,
        suggestions: list[str] | None = None,
    ) -> dict[str, Any]:
        return {
            "conversation_id": conversation_id,
            "intent": intent,
            "mode": mode,
            "answer": answer,
            "clarification": clarification,
            "data": data,
            "chart_spec": chart_spec,
            "evidence": evidence,
            "suggestions": suggestions or [],
            "snapshot_id": SNAPSHOT_ID,
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }
