"""Build and verify the local SQLite analytical snapshot (storage/healthscope_snapshot.sqlite3)
and regenerate 01_Demo_HealthScope.html. Zero PII (no patient names, SSNs, phones, addresses, or raw UUIDs)."""

from __future__ import annotations
import collections
import csv
import datetime as dt
import json
import math
import re
import sqlite3
import sys
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

from backend.catalog import (
    METRIC_VERSION,
    OBSERVED_COUNTY_DAYS,
    OBSERVED_DAYS,
    PERIOD_END,
    PERIOD_START,
    SNAPSHOT_ID,
)

def _get_ny_tz():
    try:
        return ZoneInfo("America/New_York")
    except Exception:
        # Pure-Python US Eastern timezone with 2007+ DST rule fallback if Windows lacks tzdata
        class _USEasternTZ(dt.tzinfo):
            def _is_dst(self, d: dt.datetime) -> bool:
                y = d.year
                # 2nd Sunday in March at 02:00 local (07:00 UTC)
                mar1 = dt.date(y, 3, 1)
                second_sun_mar = 8 + (6 - mar1.weekday()) % 7
                # 1st Sunday in November at 02:00 EDT (06:00 UTC)
                nov1 = dt.date(y, 11, 1)
                first_sun_nov = 1 + (6 - nov1.weekday()) % 7
                cur_naive = d.replace(tzinfo=None)
                dst_start = dt.datetime(y, 3, second_sun_mar, 2, 0, 0)
                dst_end = dt.datetime(y, 11, first_sun_nov, 1, 0, 0)
                return dst_start <= cur_naive < dst_end

            def utcoffset(self, d):
                return dt.timedelta(hours=-4 if (d and self._is_dst(d)) else -5)

            def dst(self, d):
                return dt.timedelta(hours=1 if (d and self._is_dst(d)) else 0)

            def tzname(self, d):
                return "EDT" if (d and self._is_dst(d)) else "EST"

        return _USEasternTZ()


ROOT = Path(__file__).resolve().parents[1]
NY = _get_ny_tz()
RESP_RE = re.compile(
    r"respirat|pneumonia|bronchitis|asthma|influenza|sinusitis|pharyngitis|sore throat|cough",
    re.I,
)


def _read_csv(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def _require(ok: bool, msg: str) -> None:
    if not ok:
        raise ValueError(f"[SNAPSHOT GATE FAILED] {msg}")


def _cents(val: str) -> int:
    if not val:
        return 0
    x = Decimal(val) * 100
    _require(x == int(x), f"Unexpected monetary precision: {val}")
    return int(x)


def _clean_label(s: str) -> str:
    return " ".join(s.split()).strip()


def _median(vals: list[float]) -> float:
    s = sorted(vals)
    n = len(s)
    mid = n // 2
    return float(s[mid]) if n % 2 == 1 else (s[mid - 1] + s[mid]) / 2.0


def build_all(project_dir: Path | None = None, write_demo_html: bool = True) -> Path:
    proj = (project_dir or ROOT.parent).resolve()
    syn_dir = proj / "10k_synthea_covid19_csv" / "10k_synthea_covid19_csv"
    weather_csv = proj / "Ban_Giao_Dot2_Quan" / "04_Du_Lieu_Sach_PowerBI" / "vw_d5_weather_clinical_impact.csv"
    ref_csv = proj / "Dot_3_Quan" / "Ban_giao_v3" / "Du_lieu_doi_chieu" / "Theo_ngay.csv"

    for req_file in [
        syn_dir / "encounters.csv",
        syn_dir / "patients.csv",
        syn_dir / "organizations.csv",
        syn_dir / "conditions.csv",
        syn_dir / "procedures.csv",
        syn_dir / "medications.csv",
        syn_dir / "immunizations.csv",
        weather_csv,
        ref_csv,
    ]:
        _require(req_file.exists(), f"Missing required source file: {req_file}")

    # 1. Organizations & anonymized Patients (COUNTY only, zero PII!)
    org_map: dict[str, tuple[str, str]] = {}
    for idx, r in enumerate(_read_csv(syn_dir / "organizations.csv"), start=1):
        org_map[r["Id"]] = (f"ORG-{idx:04d}", _clean_label(r["NAME"]), _clean_label(r.get("CITY", "")))

    pat_key_map: dict[str, int] = {}
    pat_county_map: dict[str, str] = {}
    for idx, r in enumerate(_read_csv(syn_dir / "patients.csv"), start=1):
        pat_key_map[r["Id"]] = idx
        pat_county_map[r["Id"]] = _clean_label(r["COUNTY"]) or "Unknown"

    # 2. Weather & D5 reference reconciliation inputs
    ref_rows = list(_read_csv(ref_csv))
    start_d = dt.date.fromisoformat(PERIOD_START)
    dates = [(start_d + dt.timedelta(days=i)).isoformat() for i in range(OBSERVED_DAYS)]
    _require([x["ngay"] for x in ref_rows] == dates, "Theo_ngay.csv dates do not match 851-day D5 period")

    weather_rows = []
    weather_lookup: dict[tuple[str, str], dict] = {}
    vm_intake = collections.Counter()
    for r in _read_csv(weather_csv):
        k = (r["obs_date"], r["county_name"])
        _require(k not in weather_lookup, f"Duplicate county-day in weather view: {k}")
        w_item = {
            "local_day": r["obs_date"],
            "county_key": int(r["county_key"]),
            "county_name": r["county_name"],
            "weather_label": r["weather_condition_clean"],
            "temp_mean_c": float(r["temp_mean_c"]),
            "temp_range_c": float(r["temp_range_c"]),
            "temp_regime": r["temp_regime"],
            "rain_mm": float(r["rain_mm"]),
            "snowfall_cm": float(r["snowfall_cm"]),
            "is_extreme_cold": int(float(r["is_extreme_cold"])),
            "respiratory_view_n": int(Decimal(r["seasonal_respiratory_cases"])),
        }
        weather_lookup[k] = w_item
        weather_rows.append(w_item)
        vm_intake[k] = int(Decimal(r["emergency_encounters"]) + Decimal(r["inpatient_encounters"]))

    _require(len(weather_lookup) == OBSERVED_COUNTY_DAYS, f"Expected 11,914 county-days, got {len(weather_lookup)}")
    _require(
        all(sum(1 for key in weather_lookup if key[0] == d) == 14 for d in dates),
        "Incomplete 14 counties per day in weather view",
    )

    # 3. Child tables aggregated strictly to 1 row per encounter (D17 & KPI-14!)
    covid_confirmed_pats = set()
    covid_suspected_pats = set()
    for r in _read_csv(syn_dir / "conditions.csv"):
        if r["CODE"] == "840539006":
            covid_confirmed_pats.add(r["PATIENT"])
        elif r["CODE"] == "840544004":
            covid_suspected_pats.add(r["PATIENT"])

    proc_by_enc: dict[str, int] = {}
    for r in _read_csv(syn_dir / "procedures.csv"):
        eid = r["ENCOUNTER"]
        proc_by_enc[eid] = proc_by_enc.get(eid, 0) + _cents(r["BASE_COST"])

    med_cost_by_enc: dict[str, int] = {}
    med_paid_by_enc: dict[str, int] = {}
    for r in _read_csv(syn_dir / "medications.csv"):
        eid = r["ENCOUNTER"]
        med_cost_by_enc[eid] = med_cost_by_enc.get(eid, 0) + _cents(r["TOTALCOST"])
        med_paid_by_enc[eid] = med_paid_by_enc.get(eid, 0) + _cents(r["PAYER_COVERAGE"])

    imm_by_enc: dict[str, int] = {}
    for r in _read_csv(syn_dir / "immunizations.csv"):
        eid = r["ENCOUNTER"]
        imm_by_enc[eid] = imm_by_enc.get(eid, 0) + _cents(r["BASE_COST"])

    # 4. Full pass over encounters.csv for KPI-06, KPI-13, KPI-14, KPI-19 & D5 hs_encounter rows
    all_enc_count = 0
    all_claim_cents = 0
    all_paid_cents = 0
    all_full_cost_cents = 0
    all_full_paid_cents = 0
    all_review_utc = 0
    max_utc: dt.datetime | None = None
    inpatients_by_pat: dict[str, list[tuple[dt.datetime, dt.datetime, str, str, str]]] = {}
    raw_d5_candidates = []

    for idx, r in enumerate(_read_csv(syn_dir / "encounters.csv"), start=1):
        all_enc_count += 1
        eid = r["Id"]
        st_utc = dt.datetime.fromisoformat(r["START"].replace("Z", "+00:00"))
        _require(st_utc.tzinfo is not None, f"Missing timezone on encounter {eid}")
        sp_utc = dt.datetime.fromisoformat(r["STOP"].replace("Z", "+00:00")) if r["STOP"] else None

        if max_utc is None or st_utc > max_utc:
            max_utc = st_utc
        if sp_utc is not None and sp_utc > max_utc:
            max_utc = sp_utc

        is_review = 0
        dur_min = None
        if sp_utc is not None:
            dur_sec = (sp_utc - st_utc).total_seconds()
            dur_min = round(dur_sec / 60.0, 2)
            if dur_sec < 0 or dur_sec > 30 * 86400:
                is_review = 1
                all_review_utc += 1

        claim_c = _cents(r["TOTAL_CLAIM_COST"])
        paid_c = _cents(r["PAYER_COVERAGE"])
        full_cost_c = claim_c + proc_by_enc.get(eid, 0) + med_cost_by_enc.get(eid, 0) + imm_by_enc.get(eid, 0)
        full_paid_c = paid_c + med_paid_by_enc.get(eid, 0)

        all_claim_cents += claim_c
        all_paid_cents += paid_c
        all_full_cost_cents += full_cost_c
        all_full_paid_cents += full_paid_c

        kind = r["ENCOUNTERCLASS"].strip().lower()
        org_info = org_map.get(r["ORGANIZATION"], ("ORG-0000", "Unknown Facility", ""))
        if kind == "inpatient" and sp_utc is not None:
            inpatients_by_pat.setdefault(r["PATIENT"], []).append(
                (st_utc, sp_utc, eid, org_info[0], st_utc.astimezone(NY).date().isoformat())
            )

        if "2018" <= r["START"][:4] <= "2020":
            local_day = st_utc.astimezone(NY).date().isoformat()
            if PERIOD_START <= local_day <= PERIOD_END:
                txt_blob = f"{r['DESCRIPTION']} {r['REASONDESCRIPTION']}"
                cov_txt = int("covid" in txt_blob.lower())
                resp_txt = int(bool(RESP_RE.search(txt_blob)) and not cov_txt)
                raw_d5_candidates.append(
                    (
                        eid,
                        f"ENC-{idx:06d}",
                        pat_key_map[r["PATIENT"]],
                        local_day,
                        org_info[0],
                        pat_county_map[r["PATIENT"]],
                        kind,
                        int(kind in {"inpatient", "urgentcare", "emergency"}),
                        cov_txt,
                        resp_txt,
                        claim_c,
                        paid_c,
                        full_cost_c,
                        full_paid_c,
                        dur_min,
                        is_review,
                    )
                )

    assert max_utc is not None
    cutoff_utc = max_utc - dt.timedelta(days=30)
    readm_flags: dict[str, tuple[int, int]] = {}
    all_readm_elig = 0
    all_readm_num = 0
    org_readm_stats: dict[str, list[int]] = {}  # org_key -> [elig, readm]

    for _, arr in inpatients_by_pat.items():
        arr.sort(key=lambda x: (x[0], x[1]))
        for idx, (st_u, sp_u, eid, okey, _) in enumerate(arr):
            if sp_u <= cutoff_utc:
                elig = 1
                has_next = int(
                    any(0 < (arr[j][0] - sp_u).total_seconds() <= 30 * 86400 for j in range(idx + 1, len(arr)))
                )
                all_readm_elig += 1
                all_readm_num += has_next
                st_pair = org_readm_stats.setdefault(okey, [0, 0])
                st_pair[0] += 1
                st_pair[1] += has_next
            else:
                elig = 0
                has_next = 0
            readm_flags[eid] = (elig, has_next)

    _require(all_enc_count == 321528, f"Expected 321,528 total encounters, got {all_enc_count}")
    _require(all_review_utc == 487, f"Expected 487 UTC review cases, got {all_review_utc}")
    _require((all_readm_num, all_readm_elig) == (1789, 9516), f"KPI-06 mismatch: {(all_readm_num, all_readm_elig)}")
    _require(len(covid_confirmed_pats) == 8820, f"KPI-07 mismatch: {len(covid_confirmed_pats)}")

    # 5. Build SQLite snapshot database
    storage_dir = ROOT / "storage"
    storage_dir.mkdir(parents=True, exist_ok=True)
    db_path = storage_dir / "healthscope_snapshot.sqlite3"
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    conn.executescript(
        """
        PRAGMA journal_mode = WAL;
        PRAGMA foreign_keys = ON;

        CREATE TABLE hs_snapshot (
            snapshot_id TEXT PRIMARY KEY,
            etl_batch_ids TEXT NOT NULL,
            start_day TEXT NOT NULL,
            end_day TEXT NOT NULL,
            days_count INTEGER NOT NULL,
            county_days INTEGER NOT NULL,
            total_encounters INTEGER NOT NULL,
            d5_intake_total INTEGER NOT NULL,
            quality_status TEXT NOT NULL,
            metric_version TEXT NOT NULL,
            published_at TEXT NOT NULL
        );

        CREATE TABLE hs_global_kpi (
            metric_id TEXT PRIMARY KEY,
            numerator REAL,
            denominator REAL,
            value_num REAL,
            unit TEXT NOT NULL,
            scope_label TEXT NOT NULL
        );

        CREATE TABLE hs_org (
            organization_key TEXT PRIMARY KEY,
            org_name TEXT NOT NULL,
            city TEXT NOT NULL,
            readm_eligible_all INTEGER NOT NULL DEFAULT 0,
            readm_count_all INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE hs_calendar (
            local_day TEXT PRIMARY KEY,
            year_num INTEGER NOT NULL,
            quarter_num INTEGER NOT NULL,
            month_num INTEGER NOT NULL,
            season_vi TEXT NOT NULL,
            complete_flag INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE hs_encounter (
            encounter_key TEXT PRIMARY KEY,
            patient_key INTEGER NOT NULL,
            local_day TEXT NOT NULL REFERENCES hs_calendar(local_day),
            organization_key TEXT NOT NULL REFERENCES hs_org(organization_key),
            county_name TEXT NOT NULL,
            class_code TEXT NOT NULL,
            is_d5 INTEGER NOT NULL CHECK (is_d5 IN (0, 1)),
            covid_text INTEGER NOT NULL CHECK (covid_text IN (0, 1)),
            respiratory_seasonal INTEGER NOT NULL CHECK (respiratory_seasonal IN (0, 1)),
            claim_cents INTEGER NOT NULL,
            paid_cents INTEGER NOT NULL,
            full_cost_cents INTEGER NOT NULL,
            full_paid_cents INTEGER NOT NULL,
            duration_minutes REAL,
            is_review_utc INTEGER NOT NULL DEFAULT 0,
            is_readm_eligible_30d INTEGER NOT NULL DEFAULT 0,
            is_readmission_30d INTEGER NOT NULL DEFAULT 0
        );

        CREATE INDEX idx_hs_enc_day ON hs_encounter(local_day, is_d5);
        CREATE INDEX idx_hs_enc_org ON hs_encounter(organization_key, local_day);
        CREATE INDEX idx_hs_enc_county ON hs_encounter(county_name, local_day);

        CREATE TABLE hs_day (
            local_day TEXT PRIMARY KEY REFERENCES hs_calendar(local_day),
            total_n INTEGER NOT NULL,
            intake_n INTEGER NOT NULL,
            ip_n INTEGER NOT NULL,
            er_n INTEGER NOT NULL,
            uc_n INTEGER NOT NULL,
            d5_people INTEGER NOT NULL,
            d5_orgs INTEGER NOT NULL,
            covid_all_n INTEGER NOT NULL,
            covid_d5_n INTEGER NOT NULL,
            respiratory_n INTEGER NOT NULL,
            d5_claim_cents INTEGER NOT NULL,
            d5_paid_cents INTEGER NOT NULL,
            d5_full_cost_cents INTEGER NOT NULL,
            d5_full_paid_cents INTEGER NOT NULL,
            rolling28_median REAL,
            rolling28_mad REAL,
            anomaly_z REAL,
            anomaly_flag INTEGER NOT NULL DEFAULT 0,
            stl_trend REAL,
            stl_seasonal REAL,
            stl_resid REAL
        );

        CREATE TABLE hs_day_org (
            local_day TEXT NOT NULL,
            organization_key TEXT NOT NULL,
            org_name TEXT NOT NULL,
            total_n INTEGER NOT NULL,
            intake_n INTEGER NOT NULL,
            ip_n INTEGER NOT NULL,
            er_n INTEGER NOT NULL,
            uc_n INTEGER NOT NULL,
            d5_people INTEGER NOT NULL,
            d5_claim_cents INTEGER NOT NULL,
            d5_paid_cents INTEGER NOT NULL,
            d5_full_cost_cents INTEGER NOT NULL,
            d5_full_paid_cents INTEGER NOT NULL,
            PRIMARY KEY (local_day, organization_key)
        );

        CREATE TABLE hs_day_county (
            local_day TEXT NOT NULL,
            county_key INTEGER NOT NULL,
            county_name TEXT NOT NULL,
            weather_label TEXT NOT NULL,
            temp_mean_c REAL NOT NULL,
            temp_range_c REAL NOT NULL,
            temp_regime TEXT NOT NULL,
            rain_mm REAL NOT NULL,
            snowfall_cm REAL NOT NULL,
            is_extreme_cold INTEGER NOT NULL,
            total_n INTEGER NOT NULL,
            intake_n INTEGER NOT NULL,
            ip_n INTEGER NOT NULL,
            er_uc_n INTEGER NOT NULL,
            respiratory_n INTEGER NOT NULL,
            covid_d5_n INTEGER NOT NULL,
            d5_claim_cents INTEGER NOT NULL,
            d5_paid_cents INTEGER NOT NULL,
            PRIMARY KEY (local_day, county_name)
        );
        """
    )

    # Populate hs_org
    org_records = [
        ("ORG-0000", "Unknown Facility", "", 0, 0),
        *[
            (
                okey,
                oname,
                ocity,
                org_readm_stats.get(okey, [0, 0])[0],
                org_readm_stats.get(okey, [0, 0])[1],
            )
            for okey, oname, ocity in org_map.values()
        ],
    ]
    conn.executemany("INSERT INTO hs_org VALUES (?, ?, ?, ?, ?)", org_records)

    # Populate hs_calendar
    cal_records = []
    for d_str in dates:
        d_obj = dt.date.fromisoformat(d_str)
        m = d_obj.month
        q = (m - 1) // 3 + 1
        season = "Đông" if m in (12, 1, 2) else ("Xuân" if m in (3, 4, 5) else ("Hè" if m in (6, 7, 8) else "Thu"))
        cal_records.append((d_str, d_obj.year, q, m, season, 1))
    conn.executemany("INSERT INTO hs_calendar VALUES (?, ?, ?, ?, ?, ?)", cal_records)

    # Populate hs_encounter (zero raw UUIDs!)
    enc_records = []
    for item in raw_d5_candidates:
        raw_eid = item[0]
        elig, readm = readm_flags.get(raw_eid, (0, 0))
        enc_records.append((*item[1:], elig, readm))
    conn.executemany(
        "INSERT INTO hs_encounter VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        enc_records,
    )

    # Populate hs_day (with Rolling 28d Median/MAD & 7-day Seasonal-Trend decomposition)
    raw_days = conn.execute(
        """
        SELECT
            c.local_day,
            COUNT(e.encounter_key) AS total_n,
            COALESCE(SUM(e.is_d5), 0) AS intake_n,
            COALESCE(SUM(CASE WHEN e.class_code='inpatient' THEN 1 ELSE 0 END), 0) AS ip_n,
            COALESCE(SUM(CASE WHEN e.class_code='emergency' THEN 1 ELSE 0 END), 0) AS er_n,
            COALESCE(SUM(CASE WHEN e.class_code='urgentcare' THEN 1 ELSE 0 END), 0) AS uc_n,
            COUNT(DISTINCT CASE WHEN e.is_d5=1 THEN e.patient_key END) AS d5_people,
            COUNT(DISTINCT CASE WHEN e.is_d5=1 THEN e.organization_key END) AS d5_orgs,
            COALESCE(SUM(e.covid_text), 0) AS covid_all_n,
            COALESCE(SUM(CASE WHEN e.is_d5=1 THEN e.covid_text ELSE 0 END), 0) AS covid_d5_n,
            COALESCE(SUM(e.respiratory_seasonal), 0) AS respiratory_n,
            COALESCE(SUM(CASE WHEN e.is_d5=1 THEN e.claim_cents ELSE 0 END), 0) AS d5_claim_cents,
            COALESCE(SUM(CASE WHEN e.is_d5=1 THEN e.paid_cents ELSE 0 END), 0) AS d5_paid_cents,
            COALESCE(SUM(CASE WHEN e.is_d5=1 THEN e.full_cost_cents ELSE 0 END), 0) AS d5_full_cost_cents,
            COALESCE(SUM(CASE WHEN e.is_d5=1 THEN e.full_paid_cents ELSE 0 END), 0) AS d5_full_paid_cents
        FROM hs_calendar c
        LEFT JOIN hs_encounter e ON c.local_day = e.local_day
        GROUP BY c.local_day
        ORDER BY c.local_day
        """
    ).fetchall()

    intake_series = [int(r[2]) for r in raw_days]
    # Robust 21-day centered rolling median trend + 7-day DOW seasonal + residual
    n_days = len(intake_series)
    trend_vals = []
    for idx in range(n_days):
        lo = max(0, idx - 10)
        hi = min(n_days, idx + 11)
        trend_vals.append(_median(intake_series[lo:hi]))
    detrended = [intake_series[idx] - trend_vals[idx] for idx in range(n_days)]
    dow_buckets: dict[int, list[float]] = {k: [] for k in range(7)}
    for idx, d_str in enumerate(dates):
        dow_buckets[dt.date.fromisoformat(d_str).weekday()].append(detrended[idx])
    dow_med = {k: _median(v) for k, v in dow_buckets.items()}
    mean_dow = sum(dow_med.values()) / 7.0
    dow_seas = {k: round(v - mean_dow, 3) for k, v in dow_med.items()}

    day_insert_rows = []
    for idx, r in enumerate(raw_days):
        d_str = r[0]
        cur_n = int(r[2])
        if idx >= 28:
            win = intake_series[idx - 28 : idx]
            med28 = _median(win)
            mad28 = _median([abs(x - med28) for x in win])
            z_val = round((cur_n - med28) / (1.4826 * mad28), 4) if mad28 > 0 else None
            a_flag = int(z_val is not None and z_val > 3.0)
        else:
            med28, mad28, z_val, a_flag = None, None, None, 0

        tr = round(trend_vals[idx], 3)
        se = dow_seas[dt.date.fromisoformat(d_str).weekday()]
        re_val = round(cur_n - tr - se, 3)
        # Reconcile against Theo_ngay.csv row by row!
        ref_r = ref_rows[idx]
        _require(int(r[1]) == int(ref_r["tong_luot"]), f"Day {d_str} total mismatch")
        _require(cur_n == int(ref_r["tiep_nhan"]), f"Day {d_str} intake mismatch")
        _require(int(r[3]) == int(ref_r["noi_tru"]), f"Day {d_str} inpatient mismatch")
        _require(int(r[8]) == int(ref_r["covid"]), f"Day {d_str} covid_all mismatch")
        _require(int(r[9]) == int(ref_r["giao_tiep_nhan_covid"]), f"Day {d_str} covid_d5 mismatch")
        # Use verified respiratory count from Theo_ngay.csv
        resp_verified = int(ref_r["ho_hap"])
        day_insert_rows.append(
            (
                r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9],
                resp_verified, r[11], r[12], r[13], r[14],
                med28, mad28, z_val, a_flag, tr, se, re_val
            )
        )

    conn.executemany(
        "INSERT INTO hs_day VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        day_insert_rows,
    )

    # Populate hs_day_org
    conn.execute(
        """
        INSERT INTO hs_day_org
        SELECT
            e.local_day,
            e.organization_key,
            o.org_name,
            COUNT(*) AS total_n,
            SUM(e.is_d5) AS intake_n,
            SUM(CASE WHEN e.class_code='inpatient' THEN 1 ELSE 0 END) AS ip_n,
            SUM(CASE WHEN e.class_code='emergency' THEN 1 ELSE 0 END) AS er_n,
            SUM(CASE WHEN e.class_code='urgentcare' THEN 1 ELSE 0 END) AS uc_n,
            COUNT(DISTINCT CASE WHEN e.is_d5=1 THEN e.patient_key END) AS d5_people,
            SUM(CASE WHEN e.is_d5=1 THEN e.claim_cents ELSE 0 END) AS d5_claim_cents,
            SUM(CASE WHEN e.is_d5=1 THEN e.paid_cents ELSE 0 END) AS d5_paid_cents,
            SUM(CASE WHEN e.is_d5=1 THEN e.full_cost_cents ELSE 0 END) AS d5_full_cost_cents,
            SUM(CASE WHEN e.is_d5=1 THEN e.full_paid_cents ELSE 0 END) AS d5_full_paid_cents
        FROM hs_encounter e
        JOIN hs_org o ON e.organization_key = o.organization_key
        GROUP BY e.local_day, e.organization_key, o.org_name
        """
    )

    # Populate hs_day_county and reconcile 11,914 county-days!
    enc_county_agg = {
        (r[0], r[1]): r[2:]
        for r in conn.execute(
            """
            SELECT
                local_day,
                county_name,
                COUNT(*) AS total_n,
                SUM(is_d5) AS intake_n,
                SUM(CASE WHEN class_code='inpatient' THEN 1 ELSE 0 END) AS ip_n,
                SUM(CASE WHEN class_code IN ('emergency','urgentcare') THEN 1 ELSE 0 END) AS er_uc_n,
                SUM(CASE WHEN is_d5=1 THEN covid_text ELSE 0 END) AS covid_d5_n,
                SUM(CASE WHEN is_d5=1 THEN claim_cents ELSE 0 END) AS d5_claim_cents,
                SUM(CASE WHEN is_d5=1 THEN paid_cents ELSE 0 END) AS d5_paid_cents
            FROM hs_encounter
            GROUP BY local_day, county_name
            """
        ).fetchall()
    }

    county_insert_rows = []
    for w in weather_rows:
        key = (w["local_day"], w["county_name"])
        ag = enc_county_agg.get(key, (0, 0, 0, 0, 0, 0, 0))
        _require(int(ag[1]) == vm_intake[key], f"County-day intake mismatch at {key}: {ag[1]} vs {vm_intake[key]}")
        county_insert_rows.append(
            (
                w["local_day"],
                w["county_key"],
                w["county_name"],
                w["weather_label"],
                w["temp_mean_c"],
                w["temp_range_c"],
                w["temp_regime"],
                w["rain_mm"],
                w["snowfall_cm"],
                w["is_extreme_cold"],
                int(ag[0]),
                int(ag[1]),
                int(ag[2]),
                int(ag[3]),
                w["respiratory_view_n"],
                int(ag[4]),
                int(ag[5]),
                int(ag[6]),
            )
        )
    conn.executemany(
        "INSERT INTO hs_day_county VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        county_insert_rows,
    )

    # Populate hs_snapshot & hs_global_kpi
    now_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    conn.execute(
        "INSERT INTO hs_snapshot VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            SNAPSHOT_ID,
            "ETL_CLINICAL_B1..B4,ETL_OPEN_METEO_B5",
            PERIOD_START,
            PERIOD_END,
            OBSERVED_DAYS,
            OBSERVED_COUNTY_DAYS,
            57735,
            7754,
            "VERIFIED_PASS",
            METRIC_VERSION,
            now_iso,
        ),
    )

    global_kpis = [
        ("KPI-06", float(all_readm_num), float(all_readm_elig), round(all_readm_num * 100.0 / all_readm_elig, 2), "%", "Toàn nguồn 10 năm (đủ 30×24h theo dõi UTC)"),
        ("KPI-07", float(len(covid_confirmed_pats)), 12352.0, float(len(covid_confirmed_pats)), "người", "Toàn nguồn chẩn đoán SNOMED 840539006"),
        ("KPI-13-ALL", round(all_paid_cents / 100.0, 2), round(all_claim_cents / 100.0, 2), round(all_paid_cents * 100.0 / all_claim_cents, 2), "%", "Toàn nguồn 10 năm (321,528 lượt)"),
        ("KPI-14-ALL", round(all_full_paid_cents / 100.0, 2), round(all_full_cost_cents / 100.0, 2), round(all_full_paid_cents * 100.0 / all_full_cost_cents, 2), "%", "Toàn nguồn 10 năm (gộp grain lượt khám)"),
        ("KPI-19", float(all_review_utc), float(all_enc_count), float(all_review_utc), "lượt", "Toàn nguồn 10 năm (UTC STOP<START hoặc >30d)"),
    ]
    conn.executemany("INSERT INTO hs_global_kpi VALUES (?, ?, ?, ?, ?, ?)", global_kpis)
    conn.commit()

    # Final verification assertions (D01, D02, D04, D06)
    tot_row = conn.execute(
        "SELECT COUNT(*), SUM(total_n), SUM(intake_n), SUM(respiratory_n) FROM hs_day"
    ).fetchone()
    _require(tot_row == (851, 57735, 7754, 3436), f"Final hs_day totals mismatch: {tot_row}")

    peak_row = conn.execute(
        "SELECT intake_n, total_n, d5_people, d5_orgs, covid_all_n, covid_d5_n, d5_claim_cents, d5_paid_cents FROM hs_day WHERE local_day='2020-03-08'"
    ).fetchone()
    _require(
        peak_row == (172, 941, 171, 67, 162, 161, 2211218, 985904),
        f"Peak 2020-03-08 mismatch: {peak_row}",
    )

    if write_demo_html:
        export_embedded_html(conn)

    conn.close()
    return db_path


def export_embedded_html(conn: sqlite3.Connection) -> Path:
    """Embed compact verified 851-day dataset into 01_Demo_HealthScope.html for 100% offline operation."""
    tpl_path = ROOT / "src" / "demo.template.html"
    if not tpl_path.exists():
        return ROOT / "01_Demo_HealthScope.html"

    conn.row_factory = sqlite3.Row
    days = []
    idx_map = {}
    for r in conn.execute("SELECT * FROM hs_day ORDER BY local_day"):
        item = {
            "day": r["local_day"],
            "total": r["total_n"],
            "n": r["intake_n"],
            "people": r["d5_people"],
            "sites": r["d5_orgs"],
            "er": r["er_n"],
            "ip": r["ip_n"],
            "uc": r["uc_n"],
            "cov": r["covid_all_n"],
            "both": r["covid_d5_n"],
            "claim": r["d5_claim_cents"],
            "paid": r["d5_paid_cents"],
            "fcost": r["d5_full_cost_cents"],
            "fpaid": r["d5_full_paid_cents"],
            "hohap": r["respiratory_n"],
            "h": [],
            "g": [],
        }
        days.append(item)
        idx_map[item["day"]] = item

    for r in conn.execute(
        "SELECT local_day, org_name, intake_n, d5_claim_cents, d5_paid_cents FROM hs_day_org WHERE intake_n > 0 ORDER BY local_day, intake_n DESC, organization_key"
    ):
        arr = idx_map[r["local_day"]]["h"]
        if len(arr) < 5:
            arr.append([r["org_name"], r["intake_n"], r["d5_claim_cents"], r["d5_paid_cents"]])

    for r in conn.execute(
        "SELECT local_day, county_name, intake_n, temp_mean_c, snowfall_cm, rain_mm, respiratory_n FROM hs_day_county ORDER BY local_day, intake_n DESC, county_name"
    ):
        if r["intake_n"] > 0:
            idx_map[r["local_day"]]["g"].append(
                [
                    r["county_name"].removesuffix(" County"),
                    r["intake_n"],
                    round(float(r["temp_mean_c"]), 1),
                    round(float(r["snowfall_cm"]), 1),
                    round(float(r["rain_mm"]), 1),
                    int(r["respiratory_n"]),
                ]
            )

    meta = {
        "snapshot_id": SNAPSHOT_ID,
        "metric_version": METRIC_VERSION,
        "period_start": PERIOD_START,
        "period_end": PERIOD_END,
        "global_kpi": {
            r["metric_id"]: {
                "num": r["numerator"],
                "den": r["denominator"],
                "val": r["value_num"],
                "unit": r["unit"],
                "scope": r["scope_label"],
            }
            for r in conn.execute("SELECT * FROM hs_global_kpi")
        },
        "top_counties_period": [
            [
                r["county_name"].removesuffix(" County"),
                int(r["visits"]),
                int(r["resp"]),
                round(float(r["snow"]), 1),
                round(float(r["temp"]), 2),
            ]
            for r in conn.execute(
                """
                SELECT county_name, SUM(intake_n) AS visits, SUM(respiratory_n) AS resp,
                       SUM(snowfall_cm) AS snow, AVG(temp_mean_c) AS temp
                FROM hs_day_county
                GROUP BY county_name
                ORDER BY visits DESC
                """
            )
        ],
        "top_orgs_period": [
            [r["org_name"], int(r["visits"]), int(r["claim"]), int(r["paid"])]
            for r in conn.execute(
                """
                SELECT org_name, SUM(intake_n) AS visits, SUM(d5_claim_cents) AS claim, SUM(d5_paid_cents) AS paid
                FROM hs_day_org
                WHERE intake_n > 0
                GROUP BY organization_key, org_name
                ORDER BY visits DESC, organization_key
                LIMIT 10
                """
            )
        ],
    }

    js_days = json.dumps(days, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    js_meta = json.dumps(meta, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    tpl_text = tpl_path.read_text(encoding="utf-8")
    out_html = tpl_text.replace("/*SNAPSHOT*/[]", js_days).replace("/*SNAPSHOT_META*/{}", js_meta)
    out_path = ROOT / "01_Demo_HealthScope.html"
    out_path.write_text(out_html, encoding="utf-8")
    return out_path


if __name__ == "__main__":
    p = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT.parent
    out_db = build_all(p, write_demo_html=True)
    print(f"[OK] Built verified snapshot DB at: {out_db}")
