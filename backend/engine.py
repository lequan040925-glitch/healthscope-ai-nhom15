"""Core Analytical, Anomaly Investigation, Scenario Simulation & Evidence Engine for HealthScope AI."""

from __future__ import annotations
import datetime as dt
import os
import sqlite3
import threading
import uuid
from pathlib import Path
from typing import Any

from backend.catalog import (
    COHORTS,
    DIMENSIONS,
    KPI_CATALOG,
    METRIC_VERSION,
    OBSERVED_COUNTY_DAYS,
    OBSERVED_DAYS,
    PERIOD_END,
    PERIOD_START,
    SNAPSHOT_ID,
    TIMEZONE_NAME,
    TOOLS_SPEC,
)
from backend.docx_export import build_report_docx

ROOT = Path(__file__).resolve().parents[1]


class DomainError(Exception):
    def __init__(self, status_code: int, code: str, message: str, details: dict | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details or {}


def fmt_vn_date(iso_date: str) -> str:
    parts = iso_date.split("-")
    return f"{parts[2]}/{parts[1]}/{parts[0]}" if len(parts) == 3 else iso_date


class HealthScopeEngine:
    def __init__(self, db_path: Path | None = None):
        self.db_path = db_path or (ROOT / "storage" / "healthscope_snapshot.sqlite3")
        if not self.db_path.exists():
            from backend.build_snapshot import build_all
            build_all(ROOT.parent, write_demo_html=True)
        self._lock = threading.Lock()
        self._evidence_seq = 0
        self._report_seq = 0
        self.evidences: dict[str, dict[str, Any]] = {}
        self.reports: dict[str, dict[str, Any]] = {}
        self.data_mode = os.getenv("DATA_MODE", "snapshot").strip().lower()
        self.db_readonly_url = os.getenv("DB_READONLY_URL", "").strip()
        self._verify_snapshot_integrity()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _verify_snapshot_integrity(self) -> None:
        with self._connect() as conn:
            snap = conn.execute("SELECT * FROM hs_snapshot WHERE snapshot_id = ?", (SNAPSHOT_ID,)).fetchone()
            day_cnt, tot_enc, tot_d5 = conn.execute(
                "SELECT COUNT(*), COALESCE(SUM(total_n),0), COALESCE(SUM(intake_n),0) FROM hs_day"
            ).fetchone()
            c_cnt = conn.execute("SELECT COUNT(*) FROM hs_day_county").fetchone()[0]
            if not snap or day_cnt != OBSERVED_DAYS or c_cnt != OBSERVED_COUNTY_DAYS or tot_enc != 57735 or tot_d5 != 7754:
                raise DomainError(
                    409,
                    "SNAPSHOT_MISMATCH",
                    "Kho dữ liệu snapshot thiếu ngày hoặc sai lệch đối soát.",
                    {"days": day_cnt, "county_days": c_cnt, "total_encounters": tot_enc, "d5_intake": tot_d5},
                )

    def _record_evidence(
        self,
        tool: str,
        metric_id: str,
        scope: str,
        sql_query: str,
        params: dict[str, Any],
        row_count: int,
        numbers: dict[str, Any],
    ) -> dict[str, Any]:
        with self._lock:
            self._evidence_seq += 1
            eid = f"E-{self._evidence_seq:04d}"
            ev = {
                "evidence_id": eid,
                "tool": tool,
                "metric_id": metric_id,
                "scope": scope,
                "sql_query": " ".join(sql_query.strip().split()),
                "bound_params": params,
                "row_count": row_count,
                "numbers": numbers,
                "snapshot_id": SNAPSHOT_ID,
                "metric_version": METRIC_VERSION,
                "created_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
            self.evidences[eid] = ev
            return ev

    def validate_date(self, date_str: str) -> str:
        try:
            d_obj = dt.date.fromisoformat(date_str)
        except Exception as exc:
            raise DomainError(422, "INVALID_DATE", f"Định dạng ngày không hợp lệ: {date_str} (cần YYYY-MM-DD).") from exc
        iso = d_obj.isoformat()
        if not (PERIOD_START <= iso <= PERIOD_END):
            raise DomainError(
                422,
                "DATE_OUT_OF_SCOPE",
                f"Ngày {fmt_vn_date(iso)} nằm ngoài kỳ khảo sát D5 ({fmt_vn_date(PERIOD_START)}–{fmt_vn_date(PERIOD_END)}).",
                {"valid_start": PERIOD_START, "valid_end": PERIOD_END, "requested": iso},
            )
        return iso

    def health(self, ai_status: dict[str, Any]) -> dict[str, Any]:
        with self._connect() as conn:
            snap = dict(conn.execute("SELECT * FROM hs_snapshot LIMIT 1").fetchone())
        return {
            "status": "ok",
            "app": "HealthScope AI",
            "group": "Nhóm 15 Healthcare (DW & BI)",
            "data_mode": self.data_mode,
            "mysql_configured": bool(self.db_readonly_url),
            "snapshot": snap,
            "timezone": TIMEZONE_NAME,
            "ai": ai_status,
            "evidence_count": len(self.evidences),
            "report_count": len(self.reports),
        }

    def get_catalog(self) -> dict[str, Any]:
        with self._connect() as conn:
            gkpi = [dict(r) for r in conn.execute("SELECT * FROM hs_global_kpi ORDER BY metric_id")]
        return {
            "snapshot_id": SNAPSHOT_ID,
            "metric_version": METRIC_VERSION,
            "period": {"start": PERIOD_START, "end": PERIOD_END, "observed_days": OBSERVED_DAYS, "county_days": OBSERVED_COUNTY_DAYS},
            "kpis": KPI_CATALOG,
            "global_verified_benchmarks": gkpi,
            "dimensions": DIMENSIONS,
            "cohorts": COHORTS,
            "tools": TOOLS_SPEC,
        }

    def get_days(self, start: str = PERIOD_START, end: str = PERIOD_END, cohort: str = "d5_intake") -> dict[str, Any]:
        s_iso = self.validate_date(start)
        e_iso = self.validate_date(end)
        if s_iso > e_iso:
            raise DomainError(422, "INVALID_PERIOD", "Ngày bắt đầu không được lớn hơn ngày kết thúc.")
        if cohort not in ("d5_intake", "all_encounters"):
            raise DomainError(422, "INVALID_COHORT", f"Cohort không hợp lệ: {cohort}")

        sql = """
            SELECT local_day, total_n, intake_n, ip_n, er_n, uc_n,
                   d5_people, d5_orgs, covid_all_n, covid_d5_n, respiratory_n,
                   d5_claim_cents, d5_paid_cents, rolling28_median, rolling28_mad, anomaly_z, anomaly_flag
            FROM hs_day
            WHERE local_day BETWEEN :start AND :end
            ORDER BY local_day
        """
        with self._connect() as conn:
            rows = [dict(r) for r in conn.execute(sql, {"start": s_iso, "end": e_iso})]

        col = "intake_n" if cohort == "d5_intake" else "total_n"
        peak_val = max((r[col] for r in rows), default=0)
        peak_days = [r["local_day"] for r in rows if r[col] == peak_val]
        return {
            "snapshot_id": SNAPSHOT_ID,
            "metric_version": METRIC_VERSION,
            "cohort": cohort,
            "period": {"start": s_iso, "end": e_iso, "count": len(rows)},
            "complete": len(rows) == (dt.date.fromisoformat(e_iso) - dt.date.fromisoformat(s_iso)).days + 1,
            "peak": {"value": peak_val, "dates": peak_days, "primary_date": peak_days[0] if peak_days else None},
            "days": rows,
        }

    # =========================================================================
    # VERIFIED BUSINESS TOOLS (CALLED BY BOTH API & AI FUNCTION CALLING)
    # =========================================================================

    def tool_find_peak(self, cohort: str = "d5_intake", start: str = PERIOD_START, end: str = PERIOD_END) -> dict[str, Any]:
        s_iso = self.validate_date(start)
        e_iso = self.validate_date(end)
        col = "intake_n" if cohort == "d5_intake" else "total_n"
        sql = f"""
            SELECT local_day, intake_n, total_n, ip_n, uc_n, er_n, d5_people, d5_orgs
            FROM hs_day
            WHERE local_day BETWEEN :start AND :end
              AND {col} = (SELECT MAX({col}) FROM hs_day WHERE local_day BETWEEN :start AND :end)
            ORDER BY local_day
        """
        with self._connect() as conn:
            rows = [dict(r) for r in conn.execute(sql, {"start": s_iso, "end": e_iso})]
        top = rows[0]
        nums = {
            "peak_date": top["local_day"],
            "peak_date_vn": fmt_vn_date(top["local_day"]),
            "peak_value": top[col],
            "intake_n": top["intake_n"],
            "total_n": top["total_n"],
            "ip_n": top["ip_n"],
            "uc_n": top["uc_n"],
            "er_n": top["er_n"],
            "tied_count": len(rows),
            "tied_dates": [r["local_day"] for r in rows],
            "tied_dates_vn": [fmt_vn_date(r["local_day"]) for r in rows],
            "period_start": s_iso,
            "period_end": e_iso,
        }
        ev = self._record_evidence(
            "find_peak",
            "D5-INTAKE" if cohort == "d5_intake" else "TOTAL-ENC",
            f"{fmt_vn_date(s_iso)}–{fmt_vn_date(e_iso)} ({cohort})",
            sql,
            {"start": s_iso, "end": e_iso, "cohort": cohort},
            len(rows),
            nums,
        )
        return {"result": nums, "evidence": ev}

    def tool_get_period(self, start: str, end: str, cohort: str = "d5_intake") -> dict[str, Any]:
        s_iso = self.validate_date(start)
        e_iso = self.validate_date(end)
        if s_iso > e_iso:
            raise DomainError(422, "INVALID_PERIOD", "Ngày bắt đầu lớn hơn ngày kết thúc.")
        sql = """
            SELECT COUNT(*) AS observed_days,
                   COALESCE(SUM(total_n), 0) AS total_encounters,
                   COALESCE(SUM(intake_n), 0) AS d5_intake,
                   COALESCE(SUM(ip_n), 0) AS inpatient,
                   COALESCE(SUM(uc_n), 0) AS urgentcare,
                   COALESCE(SUM(er_n), 0) AS emergency,
                   COALESCE(SUM(respiratory_n), 0) AS respiratory_seasonal,
                   COALESCE(SUM(covid_d5_n), 0) AS covid_d5_text,
                   COALESCE(SUM(covid_all_n), 0) AS covid_all_text
            FROM hs_day
            WHERE local_day BETWEEN :start AND :end
        """
        with self._connect() as conn:
            r = dict(conn.execute(sql, {"start": s_iso, "end": e_iso}).fetchone())
        obs = int(r["observed_days"])
        nums = {
            "start": s_iso,
            "end": e_iso,
            "period_vn": f"{fmt_vn_date(s_iso)}–{fmt_vn_date(e_iso)}",
            "observed_days": obs,
            "total_encounters": int(r["total_encounters"]),
            "d5_intake": int(r["d5_intake"]),
            "inpatient": int(r["inpatient"]),
            "urgentcare": int(r["urgentcare"]),
            "emergency": int(r["emergency"]),
            "respiratory_seasonal": int(r["respiratory_seasonal"]),
            "covid_d5_text": int(r["covid_d5_text"]),
            "covid_all_text": int(r["covid_all_text"]),
            "avg_d5_per_day": round(int(r["d5_intake"]) / obs, 2) if obs > 0 else 0.0,
        }
        ev = self._record_evidence(
            "get_period",
            "D5-INTAKE",
            f"Kỳ {nums['period_vn']} ({obs} ngày)",
            sql,
            {"start": s_iso, "end": e_iso},
            1,
            nums,
        )
        return {"result": nums, "evidence": ev}

    def tool_get_county(self, county_query: str, start: str, end: str) -> dict[str, Any]:
        s_iso = self.validate_date(start)
        e_iso = self.validate_date(end)
        c_norm = county_query.strip().removesuffix(" County").strip()
        c_full = f"{c_norm.title()} County"
        sql = """
            SELECT county_name,
                   COUNT(*) AS observed_days,
                   COALESCE(SUM(total_n), 0) AS total_encounters,
                   COALESCE(SUM(intake_n), 0) AS d5_intake,
                   COALESCE(SUM(ip_n), 0) AS inpatient,
                   COALESCE(SUM(er_uc_n), 0) AS er_uc,
                   COALESCE(SUM(respiratory_n), 0) AS respiratory_n,
                   ROUND(AVG(temp_mean_c), 1) AS temp_mean_c,
                   ROUND(SUM(snowfall_cm), 1) AS snowfall_cm,
                   ROUND(SUM(rain_mm), 1) AS rain_mm
            FROM hs_day_county
            WHERE county_name = :county_name AND local_day BETWEEN :start AND :end
            GROUP BY county_name
        """
        with self._connect() as conn:
            row = conn.execute(sql, {"county_name": c_full, "start": s_iso, "end": e_iso}).fetchone()
        if not row:
            raise DomainError(404, "COUNTY_NOT_FOUND", f"Không tìm thấy quận Massachusetts khớp '{county_query}'.")
        r = dict(row)
        scope_lbl = f"Ngày {fmt_vn_date(s_iso)}" if s_iso == e_iso else f"Kỳ {fmt_vn_date(s_iso)}–{fmt_vn_date(e_iso)}"
        nums = {
            "county": c_norm.title(),
            "county_full": r["county_name"],
            "scope_label": scope_lbl,
            "observed_days": int(r["observed_days"]),
            "total_encounters": int(r["total_encounters"]),
            "d5_intake": int(r["d5_intake"]),
            "inpatient": int(r["inpatient"]),
            "er_uc": int(r["er_uc"]),
            "respiratory_n": int(r["respiratory_n"]),
            "temp_mean_c": float(r["temp_mean_c"]),
            "snowfall_cm": float(r["snowfall_cm"]),
            "rain_mm": float(r["rain_mm"]),
        }
        ev = self._record_evidence(
            "get_county",
            "D5-INTAKE",
            f"Quận cư trú {nums['county']} · {scope_lbl}",
            sql,
            {"county_name": c_full, "start": s_iso, "end": e_iso},
            1,
            nums,
        )
        return {"result": nums, "evidence": ev}

    def tool_get_day(self, date_str: str, cohort: str = "d5_intake") -> dict[str, Any]:
        d_iso = self.validate_date(date_str)
        sql = "SELECT * FROM hs_day WHERE local_day = :day"
        with self._connect() as conn:
            row = conn.execute(sql, {"day": d_iso}).fetchone()
        if not row:
            raise DomainError(404, "DAY_NOT_FOUND", f"Không tìm thấy dữ liệu ngày {d_iso}.")
        r = dict(row)
        nums = {
            "date": d_iso,
            "date_vn": fmt_vn_date(d_iso),
            "total_encounters": r["total_n"],
            "d5_intake": r["intake_n"],
            "inpatient": r["ip_n"],
            "urgentcare": r["uc_n"],
            "emergency": r["er_n"],
            "unique_patients_d5": r["d5_people"],
            "unique_facilities_d5": r["d5_orgs"],
            "covid_d5_text": r["covid_d5_n"],
            "covid_all_text": r["covid_all_n"],
            "respiratory_seasonal": r["respiratory_n"],
        }
        ev = self._record_evidence(
            "get_day",
            "D5-INTAKE",
            f"Ngày {fmt_vn_date(d_iso)} ({cohort})",
            sql,
            {"day": d_iso},
            1,
            nums,
        )
        return {"result": nums, "evidence": ev}

    def tool_get_finance(
        self,
        date_str: str | None = None,
        start: str | None = None,
        end: str | None = None,
        cohort: str = "d5_intake",
        metric_id: str = "KPI-13",
    ) -> dict[str, Any]:
        metric_id = metric_id.upper()
        if metric_id not in ("KPI-13", "KPI-14"):
            raise DomainError(422, "INVALID_METRIC", f"Chỉ hỗ trợ KPI-13 hoặc KPI-14 cho tài chính, nhận: {metric_id}")

        if date_str:
            s_iso = e_iso = self.validate_date(date_str)
            scope_lbl = f"Ngày {fmt_vn_date(s_iso)} · Nhóm tiếp nhận D5"
        else:
            s_iso = self.validate_date(start or PERIOD_START)
            e_iso = self.validate_date(end or PERIOD_END)
            scope_lbl = f"Kỳ {fmt_vn_date(s_iso)}–{fmt_vn_date(e_iso)} · Nhóm tiếp nhận D5"

        cost_col = "d5_claim_cents" if metric_id == "KPI-13" else "d5_full_cost_cents"
        paid_col = "d5_paid_cents" if metric_id == "KPI-13" else "d5_full_paid_cents"
        sql = f"""
            SELECT COALESCE(SUM(intake_n), 0) AS visits,
                   COALESCE(SUM({cost_col}), 0) AS cost_cents,
                   COALESCE(SUM({paid_col}), 0) AS paid_cents
            FROM hs_day
            WHERE local_day BETWEEN :start AND :end
        """
        with self._connect() as conn:
            row = dict(conn.execute(sql, {"start": s_iso, "end": e_iso}).fetchone())

        cost_c = int(row["cost_cents"])
        paid_c = int(row["paid_cents"])
        gap_c = cost_c - paid_c
        ratio_pct = round(paid_c * 100.0 / cost_c, 2) if cost_c > 0 else None
        nums = {
            "metric_id": metric_id,
            "scope_label": scope_lbl,
            "visits": int(row["visits"]),
            "claim_usd": round(cost_c / 100.0, 2),
            "paid_usd": round(paid_c / 100.0, 2),
            "gap_usd": round(gap_c / 100.0, 2),
            "coverage_pct": ratio_pct,
            "has_denominator": cost_c > 0,
        }
        ev = self._record_evidence(
            "get_finance",
            metric_id,
            scope_lbl,
            sql,
            {"start": s_iso, "end": e_iso, "metric_id": metric_id},
            1,
            nums,
        )
        return {"result": nums, "evidence": ev}

    def tool_rank_groups(
        self,
        group_by: str = "organization",
        date_str: str | None = None,
        start: str | None = None,
        end: str | None = None,
        metric: str = "visits",
        top_n: int = 3,
    ) -> dict[str, Any]:
        if group_by not in ("organization", "county"):
            raise DomainError(422, "INVALID_DIMENSION", f"group_by phải là 'organization' hoặc 'county', nhận: {group_by}")
        if metric not in ("visits", "claim"):
            raise DomainError(422, "INVALID_METRIC", f"metric phải là 'visits' hoặc 'claim', nhận: {metric}")
        top_n = max(1, min(int(top_n), 20))

        if date_str:
            s_iso = e_iso = self.validate_date(date_str)
            scope_lbl = f"Ngày {fmt_vn_date(s_iso)}"
        else:
            s_iso = self.validate_date(start or PERIOD_START)
            e_iso = self.validate_date(end or PERIOD_END)
            scope_lbl = f"Kỳ {fmt_vn_date(s_iso)}–{fmt_vn_date(e_iso)}"

        order_col = "visits" if metric == "visits" else "claim_cents"
        with self._connect() as conn:
            if group_by == "organization":
                sql = f"""
                    SELECT organization_key, org_name,
                           SUM(intake_n) AS visits,
                           SUM(d5_claim_cents) AS claim_cents,
                           SUM(d5_paid_cents) AS paid_cents
                    FROM hs_day_org
                    WHERE local_day BETWEEN :start AND :end AND intake_n > 0
                    GROUP BY organization_key, org_name
                    ORDER BY {order_col} DESC, organization_key ASC
                    LIMIT :top_n
                """
                raw = [dict(r) for r in conn.execute(sql, {"start": s_iso, "end": e_iso, "top_n": top_n})]
                items = [
                    {
                        "rank": idx + 1,
                        "key": r["organization_key"],
                        "name": r["org_name"].title() if r["org_name"].isupper() else r["org_name"],
                        "raw_name": r["org_name"],
                        "visits": int(r["visits"]),
                        "claim_usd": round(int(r["claim_cents"]) / 100.0, 2),
                        "paid_usd": round(int(r["paid_cents"]) / 100.0, 2),
                    }
                    for idx, r in enumerate(raw)
                ]
            else:
                sql = f"""
                    SELECT county_name,
                           SUM(intake_n) AS visits,
                           SUM(respiratory_n) AS respiratory_n,
                           SUM(d5_claim_cents) AS claim_cents,
                           ROUND(AVG(temp_mean_c), 1) AS temp_mean_c,
                           ROUND(SUM(snowfall_cm), 1) AS snowfall_cm,
                           ROUND(SUM(rain_mm), 1) AS rain_mm
                    FROM hs_day_county
                    WHERE local_day BETWEEN :start AND :end
                    GROUP BY county_name
                    HAVING SUM(intake_n) > 0
                    ORDER BY {order_col} DESC, county_name ASC
                    LIMIT :top_n
                """
                raw = [dict(r) for r in conn.execute(sql, {"start": s_iso, "end": e_iso, "top_n": top_n})]
                items = [
                    {
                        "rank": idx + 1,
                        "county": r["county_name"].removesuffix(" County"),
                        "county_full": r["county_name"],
                        "visits": int(r["visits"]),
                        "respiratory_n": int(r["respiratory_n"]),
                        "claim_usd": round(int(r["claim_cents"]) / 100.0, 2),
                        "temp_mean_c": float(r["temp_mean_c"]),
                        "snowfall_cm": float(r["snowfall_cm"]),
                        "rain_mm": float(r["rain_mm"]),
                    }
                    for idx, r in enumerate(raw)
                ]

        nums = {"group_by": group_by, "metric": metric, "scope_label": scope_lbl, "top_n": top_n, "items": items}
        ev = self._record_evidence(
            "rank_groups",
            "D5-INTAKE" if metric == "visits" else "KPI-13",
            f"{scope_lbl} · Xếp hạng {group_by}",
            sql,
            {"start": s_iso, "end": e_iso, "top_n": top_n},
            len(items),
            nums,
        )
        return {"result": nums, "evidence": ev}

    def tool_investigate_day(self, focus_date: str) -> dict[str, Any]:
        d_iso = self.validate_date(focus_date)
        with self._connect() as conn:
            all_days = [dict(r) for r in conn.execute("SELECT * FROM hs_day ORDER BY local_day")]
            idx = next((i for i, r in enumerate(all_days) if r["local_day"] == d_iso), -1)
            if idx < 0:
                raise DomainError(404, "DAY_NOT_FOUND", f"Không tìm thấy ngày {d_iso}")

            cur = all_days[idx]
            # 29-day window centered around idx, shifted at boundaries (D05!)
            win_start = max(0, min(idx - 14, len(all_days) - 29))
            window_29d = [
                {
                    "day": r["local_day"],
                    "day_vn": fmt_vn_date(r["local_day"]),
                    "intake_n": r["intake_n"],
                    "total_n": r["total_n"],
                    "is_focus": r["local_day"] == d_iso,
                }
                for r in all_days[win_start : win_start + 29]
            ]

            prior_28 = all_days[max(0, idx - 28) : idx]
            has_baseline = len(prior_28) == 28
            contributions = []
            if has_baseline:
                med_28 = float(cur["rolling28_median"])
                mad_28 = float(cur["rolling28_mad"])
                rob_z = float(cur["anomaly_z"]) if cur["anomaly_z"] is not None else None
                if mad_28 == 0 or rob_z is None:
                    status_lbl = "MAD bằng 0 · Chưa chấm điểm"
                elif rob_z > 3.0:
                    status_lbl = "Tăng bất thường theo quy tắc thử nghiệm (Z > 3)"
                else:
                    status_lbl = "Chưa vượt ngưỡng phát hiện tăng (Z <= 3)"

                for col, label in [("ip_n", "Nội trú"), ("uc_n", "Khám khẩn"), ("er_n", "Cấp cứu"), ("intake_n", "Tổng")]:
                    mean_base = sum(x[col] for x in prior_28) / 28.0
                    cur_v = int(cur[col])
                    contributions.append(
                        {
                            "key": col,
                            "label": label,
                            "mean_28d": round(mean_base, 2),
                            "current": cur_v,
                            "delta": round(cur_v - mean_base, 2),
                        }
                    )
            else:
                med_28, mad_28, rob_z = None, None, None
                status_lbl = "Chưa đủ 28 ngày lịch sử liền trước để chấm điểm"

            fac_rows = [
                {
                    "key": r["organization_key"],
                    "name": r["org_name"],
                    "visits": int(r["intake_n"]),
                    "claim_usd": round(int(r["d5_claim_cents"]) / 100.0, 2),
                }
                for r in conn.execute(
                    """
                    SELECT organization_key, org_name, intake_n, d5_claim_cents
                    FROM hs_day_org
                    WHERE local_day = :day AND intake_n > 0
                    ORDER BY intake_n DESC, organization_key ASC
                    LIMIT 5
                    """,
                    {"day": d_iso},
                )
            ]

            cty_rows = [
                {
                    "county": r["county_name"].removesuffix(" County"),
                    "county_full": r["county_name"],
                    "visits": int(r["intake_n"]),
                    "temp_mean_c": round(float(r["temp_mean_c"]), 1),
                    "snowfall_cm": round(float(r["snowfall_cm"]), 1),
                    "rain_mm": round(float(r["rain_mm"]), 1),
                    "weather_label": r["weather_label"],
                }
                for r in conn.execute(
                    """
                    SELECT county_name, intake_n, temp_mean_c, snowfall_cm, rain_mm, weather_label
                    FROM hs_day_county
                    WHERE local_day = :day AND intake_n > 0
                    ORDER BY intake_n DESC, county_name ASC
                    LIMIT 5
                    """,
                    {"day": d_iso},
                )
            ]

        claim_c = int(cur["d5_claim_cents"])
        paid_c = int(cur["d5_paid_cents"])
        cov_pct = round(paid_c * 100.0 / claim_c, 2) if claim_c > 0 else None

        payload = {
            "focus_date": d_iso,
            "focus_date_vn": fmt_vn_date(d_iso),
            "total_encounters": int(cur["total_n"]),
            "d5_intake": int(cur["intake_n"]),
            "inpatient": int(cur["ip_n"]),
            "urgentcare": int(cur["uc_n"]),
            "emergency": int(cur["er_n"]),
            "unique_patients": int(cur["d5_people"]),
            "unique_facilities": int(cur["d5_orgs"]),
            "covid_d5_text": int(cur["covid_d5_n"]),
            "covid_all_text": int(cur["covid_all_n"]),
            "respiratory_seasonal": int(cur["respiratory_n"]),
            "anomaly": {
                "has_baseline": has_baseline,
                "median_28d": med_28,
                "mad_28d": mad_28,
                "robust_z": round(rob_z, 2) if rob_z is not None else None,
                "is_flagged": bool(cur["anomaly_flag"]),
                "status_label": status_lbl,
                "stl_trend": cur["stl_trend"],
                "stl_seasonal": cur["stl_seasonal"],
                "stl_resid": cur["stl_resid"],
            },
            "contributions": contributions,
            "finance_kpi13": {
                "metric_id": "KPI-13",
                "claim_usd": round(claim_c / 100.0, 2),
                "paid_usd": round(paid_c / 100.0, 2),
                "gap_usd": round((claim_c - paid_c) / 100.0, 2),
                "coverage_pct": cov_pct,
            },
            "top_facilities": fac_rows,
            "top_counties": cty_rows,
            "window_29d": window_29d,
            "snapshot_id": SNAPSHOT_ID,
            "metric_version": METRIC_VERSION,
        }
        ev = self._record_evidence(
            "investigate_day",
            "D5-INTAKE+KPI-13",
            f"Điều tra ngày {fmt_vn_date(d_iso)} (cửa sổ 28 ngày trước)",
            "SELECT * FROM hs_day WHERE local_day = :day; -- kèm 28 ngày liền trước, hs_day_org, hs_day_county",
            {"day": d_iso, "window": 28},
            1,
            {
                "focus_date": d_iso,
                "total_encounters": payload["total_encounters"],
                "d5_intake": payload["d5_intake"],
                "inpatient": payload["inpatient"],
                "median_28d": med_28,
                "mad_28d": mad_28,
                "robust_z": payload["anomaly"]["robust_z"],
                "contributions": contributions,
                "claim_usd": payload["finance_kpi13"]["claim_usd"],
                "paid_usd": payload["finance_kpi13"]["paid_usd"],
                "coverage_pct": cov_pct,
            },
        )
        payload["evidence"] = ev
        return payload

    def tool_simulate(
        self,
        growth_pct: int = 0,
        capacity: int = 75,
        max_days: int = 15,
        start: str = PERIOD_START,
        end: str = PERIOD_END,
    ) -> dict[str, Any]:
        s_iso = self.validate_date(start)
        e_iso = self.validate_date(end)
        if not (0 <= int(growth_pct) <= 100):
            raise DomainError(422, "INVALID_GROWTH", "growth_pct phải nằm trong khoảng 0..100 (%).")
        if int(capacity) < 0 or int(max_days) < 0:
            raise DomainError(422, "NEGATIVE_PARAM", "capacity và max_days không được âm.")

        g = int(growth_pct)
        cap = int(capacity)
        goal = int(max_days)

        sql = "SELECT local_day, intake_n FROM hs_day WHERE local_day BETWEEN :start AND :end ORDER BY local_day"
        with self._connect() as conn:
            base_rows = conn.execute(sql, {"start": s_iso, "end": e_iso}).fetchall()
        if not base_rows:
            raise DomainError(409, "EMPTY_SERIES", "Chưa có dữ liệu trong khoảng ngày yêu cầu.")

        # Half-up daily rounding: floor((n * (100 + g) + 50) / 100)
        sim_vals = [(int(r["intake_n"]) * (100 + g) + 50) // 100 for r in base_rows]
        n_obs = len(sim_vals)
        sorted_desc = sorted(sim_vals, reverse=True)
        min_cap = 0 if goal >= n_obs else int(sorted_desc[goal])

        def eval_k(k: int) -> dict[str, Any]:
            d_over = 0
            d_eq = 0
            ex = 0
            for v in sim_vals:
                if v > k:
                    d_over += 1
                    ex += v - k
                elif v == k:
                    d_eq += 1
            return {
                "capacity": k,
                "days_over": d_over,
                "days_equal": d_eq,
                "excess": ex,
                "meets_goal": d_over <= goal,
            }

        tested_res = eval_k(cap)
        min_res = eval_k(min_cap)
        lower_res = eval_k(min_cap - 1) if min_cap > 0 else None

        candidate_ks = sorted({25, max(0, min_cap - 1), min_cap, 70, 75, cap})
        comp_table = [eval_k(k) for k in candidate_ks]

        payload = {
            "observed_days": n_obs,
            "period": {"start": s_iso, "end": e_iso},
            "growth_pct": g,
            "max_days": goal,
            "visits": sum(sim_vals),
            "total_simulated_visits": sum(sim_vals),
            "peak_simulated": sorted_desc[0],
            "tested": tested_res,
            "minimum": min_res,
            "lower_neighbor": lower_res,
            "comparison_table": comp_table,
            "unit": "visits_per_day",
            "metric_version": METRIC_VERSION,
            "snapshot_id": SNAPSHOT_ID,
            "mode": "historical_scenario",
        }
        ev = self._record_evidence(
            "simulate",
            "D5-INTAKE-SIM",
            f"Kịch bản {fmt_vn_date(s_iso)}–{fmt_vn_date(e_iso)} (g=+{g}%, mục tiêu <={goal} ngày, thử K={cap})",
            sql,
            {"start": s_iso, "end": e_iso, "growth_pct": g, "capacity": cap, "max_days": goal},
            n_obs,
            {
                "observed_days": n_obs,
                "total_simulated_visits": payload["total_simulated_visits"],
                "tested": tested_res,
                "minimum": min_res,
                "lower_neighbor": lower_res,
            },
        )
        payload["evidence"] = ev
        return payload

    def tool_get_readmission(self, org_query: str | None = None) -> dict[str, Any]:
        with self._connect() as conn:
            if org_query:
                sql = """
                    SELECT organization_key, org_name, readm_eligible_all, readm_count_all
                    FROM hs_org
                    WHERE LOWER(org_name) LIKE :q AND readm_eligible_all > 0
                    ORDER BY readm_eligible_all DESC
                    LIMIT 5
                """
                rows = [dict(r) for r in conn.execute(sql, {"q": f"%{org_query.lower().strip()}%"})]
                items = [
                    {
                        "org_name": r["org_name"],
                        "readmissions": int(r["readm_count_all"]),
                        "eligible_discharges": int(r["readm_eligible_all"]),
                        "rate_pct": round(int(r["readm_count_all"]) * 100.0 / int(r["readm_eligible_all"]), 2),
                    }
                    for r in rows
                ]
                nums = {"scope": f"Cơ sở khớp '{org_query}' (toàn nguồn đủ 30×24h theo dõi UTC)", "items": items}
            else:
                sql = "SELECT * FROM hs_global_kpi WHERE metric_id = 'KPI-06'"
                r = dict(conn.execute(sql).fetchone())
                nums = {
                    "scope": r["scope_label"],
                    "readmissions": int(r["numerator"]),
                    "eligible_discharges": int(r["denominator"]),
                    "rate_pct": float(r["value_num"]),
                }
        ev = self._record_evidence("get_readmission", "KPI-06", nums["scope"], sql, {"org_query": org_query}, 1, nums)
        return {"result": nums, "evidence": ev}

    def create_report(
        self,
        focus_date: str = "2020-03-08",
        growth_pct: int = 0,
        capacity: int = 75,
        max_days: int = 15,
        narrative: str | None = None,
        narrative_mode: str = "deterministic_template",
    ) -> dict[str, Any]:
        inv = self.tool_investigate_day(focus_date)
        sim = self.tool_simulate(growth_pct=growth_pct, capacity=capacity, max_days=max_days)

        ev_ids = [inv["evidence"]["evidence_id"], sim["evidence"]["evidence_id"]]
        if not narrative:
            fin = inv["finance_kpi13"]
            cov_s = f"{fin['coverage_pct']:.2f}%" if fin["coverage_pct"] is not None else "chưa có mẫu số"
            lead_contrib = ""
            if inv["contributions"]:
                ip_c = inv["contributions"][0]
                lead_contrib = f" Chênh lệch so với trung bình 28 ngày trước tập trung ở nhóm Nội trú ({ip_c['delta']:+.2f} lượt/ngày)."
            narrative = (
                f"[Tổng hợp đã kiểm chứng] Ngày {inv['focus_date_vn']} ghi nhận {inv['d5_intake']:,} lượt tiếp nhận D5 "
                f"trên tổng {inv['total_encounters']:,} lượt khám ({inv['unique_patients']:,} bệnh nhân tại {inv['unique_facilities']:,} cơ sở)."
                f"{lead_contrib} Phí cấp lượt nhóm D5 là ${fin['claim_usd']:,.2f} USD, bảo hiểm chi trả ${fin['paid_usd']:,.2f} USD (KPI-13: {cov_s}). "
                f"Xét riêng toàn kỳ {sim['observed_days']} ngày với giả định nhu cầu +{sim['growth_pct']}%, ngưỡng tiếp nhận nguyên nhỏ nhất để không quá "
                f"{sim['max_days']} ngày vượt là {sim['minimum']['capacity']} lượt/ngày ({sim['minimum']['days_over']} ngày vượt, {sim['minimum']['excess']:,} lượt vượt)."
            )

        with self._lock:
            self._report_seq += 1
            rid = f"R-{dt.date.today().strftime('%Y%m%d')}-{self._report_seq:03d}"
            rep = {
                "report_id": rid,
                "snapshot_id": SNAPSHOT_ID,
                "metric_version": METRIC_VERSION,
                "created_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "focus_date": inv["focus_date"],
                "scenario_params": {"growth_pct": int(growth_pct), "capacity": int(capacity), "max_days": int(max_days)},
                "investigation": inv,
                "scenario": sim,
                "narrative": narrative,
                "narrative_mode": narrative_mode,
                "evidence_ids": ev_ids,
                "filename_stem": f"HealthScope_{inv['focus_date']}_G{growth_pct}_K{capacity}",
            }
            self.reports[rid] = rep
            return rep

    def export_report_docx(self, report_id: str) -> tuple[str, bytes]:
        if report_id not in self.reports:
            raise DomainError(404, "REPORT_NOT_FOUND", f"Không tìm thấy báo cáo {report_id}.")
        rep = self.reports[report_id]
        docx_bytes = build_report_docx(rep)
        return f"{rep['filename_stem']}.docx", docx_bytes
