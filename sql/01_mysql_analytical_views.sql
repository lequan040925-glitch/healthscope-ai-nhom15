-- =============================================================================
-- HEALTHSCOPE AI · NHÓM 15 HEALTHCARE (DW & BI)
-- TẦNG VIEW PHÂN TÍCH (ANALYTICAL VIEWS) & BẢNG PHIÊN BẢN SNAPSHOT TRÊN MYSQL 8.0
-- Cơ sở dữ liệu: synthea_healthcare_dw
-- Mục tiêu:
--   1. Cung cấp hợp đồng dữ liệu chỉ đọc (Read-only Contract) cho HealthScope AI:
--      hs_calendar, hs_encounter, hs_day, hs_day_org, hs_day_county, hs_snapshot
--   2. Ẩn toàn bộ thông tin định danh cá nhân (PII: tên, SSN, địa chỉ, SĐT):
--      patient_key băm ẩn danh một chiều SHA2, không lộ mã bệnh nhân thô.
--   3. Bảo toàn tuyệt đối grain lượt khám (1 dòng = 1 encounter), đơn vị tiền xu (cents),
--      giờ địa phương America/New_York trong kỳ chuẩn D5 (2018-01-01 -> 2020-04-30).
-- =============================================================================

USE synthea_healthcare_dw;

-- -----------------------------------------------------------------------------
-- 1. BẢNG QUẢN LÝ PHIÊN BẢN ĐỐI SOÁT (hs_snapshot — Grain: 1 phiên bản phát hành)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS hs_snapshot (
    snapshot_id      VARCHAR(64)  NOT NULL PRIMARY KEY,
    etl_batch_ids    VARCHAR(120) NOT NULL,
    start_day        DATE         NOT NULL,
    end_day          DATE         NOT NULL,
    days_count       INT          NOT NULL,
    county_days      INT          NOT NULL,
    total_encounters INT          NOT NULL,
    d5_intake_total  INT          NOT NULL,
    quality_status   VARCHAR(30)  NOT NULL DEFAULT 'VERIFIED_PASS',
    metric_version   VARCHAR(30)  NOT NULL DEFAULT 'NHOM15-KPI-v1.0',
    published_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

REPLACE INTO hs_snapshot (
    snapshot_id, etl_batch_ids, start_day, end_day,
    days_count, county_days, total_encounters, d5_intake_total,
    quality_status, metric_version
)
VALUES (
    'nhom15-201801-202004-v1',
    'ETL_CLINICAL_B1..B4,ETL_OPEN_METEO_B5',
    '2018-01-01',
    '2020-04-30',
    851,
    11914,
    57735,
    7754,
    'VERIFIED_PASS',
    'NHOM15-KPI-v1.0'
);

-- -----------------------------------------------------------------------------
-- 2. VIEW LỊCH CHUẨN 851 NGÀY (hs_calendar — Grain: 1 ngày địa phương MA)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW hs_calendar AS
SELECT DISTINCT
    fw.obs_date                         AS local_day,
    YEAR(fw.obs_date)                   AS year_num,
    QUARTER(fw.obs_date)                AS quarter_num,
    MONTH(fw.obs_date)                  AS month_num,
    CASE
        WHEN MONTH(fw.obs_date) IN (12, 1, 2) THEN 'Đông'
        WHEN MONTH(fw.obs_date) IN (3, 4, 5)  THEN 'Xuân'
        WHEN MONTH(fw.obs_date) IN (6, 7, 8)  THEN 'Hè'
        ELSE 'Thu'
    END                                 AS season_vi,
    1                                   AS complete_flag
FROM fact_weather fw
WHERE fw.obs_date BETWEEN '2018-01-01' AND '2020-04-30';

-- -----------------------------------------------------------------------------
-- 3. VIEW LƯỢT KHÁM ĐÃ ẨN DANH PII (hs_encounter — Grain: 1 lượt khám)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW hs_encounter AS
SELECT
    e.encounter_id                                                  AS encounter_key,
    SHA2(CONCAT('HS15:', e.patient_id), 256)                        AS patient_key,
    DATE(e.start_dt)                                                AS local_day,
    e.organization_id                                               AS organization_key,
    COALESCE(dc.county_key, -1)                                     AS county_key,
    COALESCE(dc.county_name, COALESCE(p.county, 'Unknown'))         AS county_name,
    LOWER(TRIM(e.encounter_class))                                  AS class_code,
    CASE
        WHEN LOWER(TRIM(e.encounter_class)) IN ('inpatient', 'emergency', 'urgentcare')
        THEN 1 ELSE 0
    END                                                             AS is_d5,
    CASE
        WHEN LOWER(CONCAT(COALESCE(e.description, ''), ' ', COALESCE(e.reason_description, ''))) LIKE '%covid%'
        THEN 1 ELSE 0
    END                                                             AS covid_text,
    CASE
        WHEN (LOWER(COALESCE(e.description, '')) REGEXP 'respirat|pneumonia|bronchitis|asthma|influenza|sinusitis|pharyngitis|sore throat|cough'
           OR LOWER(COALESCE(e.reason_description, '')) REGEXP 'respirat|pneumonia|bronchitis|asthma|influenza|sinusitis|pharyngitis|sore throat|cough')
         AND LOWER(COALESCE(e.description, '')) NOT LIKE '%covid%'
         AND LOWER(COALESCE(e.reason_description, '')) NOT LIKE '%covid%'
        THEN 1 ELSE 0
    END                                                             AS respiratory_seasonal,
    CAST(ROUND(COALESCE(e.total_claim_cost, 0) * 100, 0) AS SIGNED) AS claim_cents,
    CAST(ROUND(COALESCE(e.payer_coverage, 0) * 100, 0) AS SIGNED)   AS paid_cents,
    e.dq_flag                                                       AS dq_flag
FROM stg_encounters e
JOIN stg_patients p
  ON e.patient_id = p.patient_id
LEFT JOIN dim_county dc
  ON p.county = dc.county_name
WHERE e.start_dt >= '2018-01-01'
  AND e.start_dt <  '2020-05-01';

-- -----------------------------------------------------------------------------
-- 4. VIEW NGÀY TOÀN MẠNG LƯỚI (hs_day — Grain: 1 ngày toàn bang Massachusetts)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW hs_day AS
SELECT
    c.local_day,
    COUNT(e.encounter_key)                                                AS total_n,
    COALESCE(SUM(e.is_d5), 0)                                             AS intake_n,
    COALESCE(SUM(CASE WHEN e.class_code = 'inpatient'  THEN 1 ELSE 0 END), 0) AS ip_n,
    COALESCE(SUM(CASE WHEN e.class_code = 'emergency'  THEN 1 ELSE 0 END), 0) AS er_n,
    COALESCE(SUM(CASE WHEN e.class_code = 'urgentcare' THEN 1 ELSE 0 END), 0) AS uc_n,
    COUNT(DISTINCT CASE WHEN e.is_d5 = 1 THEN e.patient_key END)          AS d5_people,
    COUNT(DISTINCT CASE WHEN e.is_d5 = 1 THEN e.organization_key END)     AS d5_orgs,
    COALESCE(SUM(e.covid_text), 0)                                        AS covid_all_n,
    COALESCE(SUM(CASE WHEN e.is_d5 = 1 THEN e.covid_text ELSE 0 END), 0)  AS covid_d5_n,
    COALESCE(SUM(e.respiratory_seasonal), 0)                              AS respiratory_n,
    COALESCE(SUM(CASE WHEN e.is_d5 = 1 THEN e.claim_cents ELSE 0 END), 0) AS d5_claim_cents,
    COALESCE(SUM(CASE WHEN e.is_d5 = 1 THEN e.paid_cents  ELSE 0 END), 0) AS d5_paid_cents
FROM hs_calendar c
LEFT JOIN hs_encounter e
  ON e.local_day = c.local_day
GROUP BY c.local_day;

-- -----------------------------------------------------------------------------
-- 5. VIEW NGÀY × CƠ SỞ Y TẾ (hs_day_org — Grain: 1 cơ sở trong 1 ngày)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW hs_day_org AS
SELECT
    e.local_day,
    e.organization_key,
    COUNT(*)                                                          AS total_n,
    SUM(e.is_d5)                                                      AS intake_n,
    SUM(CASE WHEN e.class_code = 'inpatient'  THEN 1 ELSE 0 END)      AS ip_n,
    SUM(CASE WHEN e.class_code = 'emergency'  THEN 1 ELSE 0 END)      AS er_n,
    SUM(CASE WHEN e.class_code = 'urgentcare' THEN 1 ELSE 0 END)      AS uc_n,
    COUNT(DISTINCT CASE WHEN e.is_d5 = 1 THEN e.patient_key END)      AS d5_people,
    SUM(CASE WHEN e.is_d5 = 1 THEN e.claim_cents ELSE 0 END)          AS d5_claim_cents,
    SUM(CASE WHEN e.is_d5 = 1 THEN e.paid_cents  ELSE 0 END)          AS d5_paid_cents
FROM hs_encounter e
GROUP BY e.local_day, e.organization_key;

-- -----------------------------------------------------------------------------
-- 6. VIEW NGÀY × QUẬN CƯ TRÚ KÈM THỜI TIẾT (hs_day_county — Grain: 1 quận × 1 ngày)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW hs_day_county AS
SELECT
    fw.obs_date                                         AS local_day,
    fw.county_key                                       AS county_key,
    dc.county_name                                      AS county_name,
    fw.weather_condition_clean                          AS weather_label,
    fw.temp_mean_c                                      AS temp_mean_c,
    fw.temp_range_c                                     AS temp_range_c,
    fw.temp_regime                                      AS temp_regime,
    fw.rain_mm                                          AS rain_mm,
    fw.snowfall_cm                                      AS snowfall_cm,
    fw.is_extreme_cold                                  AS is_extreme_cold,
    COALESCE(agg.total_n, 0)                            AS total_n,
    COALESCE(agg.intake_n, 0)                           AS intake_n,
    COALESCE(agg.ip_n, 0)                               AS ip_n,
    COALESCE(agg.er_uc_n, 0)                            AS er_uc_n,
    COALESCE(agg.respiratory_n, 0)                      AS respiratory_n,
    COALESCE(agg.covid_d5_n, 0)                         AS covid_d5_n,
    COALESCE(agg.d5_claim_cents, 0)                     AS d5_claim_cents,
    COALESCE(agg.d5_paid_cents, 0)                      AS d5_paid_cents
FROM fact_weather fw
JOIN dim_county dc
  ON fw.county_key = dc.county_key
LEFT JOIN (
    SELECT
        local_day,
        county_key,
        COUNT(*)                                                     AS total_n,
        SUM(is_d5)                                                   AS intake_n,
        SUM(CASE WHEN class_code = 'inpatient' THEN 1 ELSE 0 END)    AS ip_n,
        SUM(CASE WHEN class_code IN ('emergency', 'urgentcare') THEN 1 ELSE 0 END) AS er_uc_n,
        SUM(respiratory_seasonal)                                    AS respiratory_n,
        SUM(CASE WHEN is_d5 = 1 THEN covid_text ELSE 0 END)          AS covid_d5_n,
        SUM(CASE WHEN is_d5 = 1 THEN claim_cents ELSE 0 END)         AS d5_claim_cents,
        SUM(CASE WHEN is_d5 = 1 THEN paid_cents  ELSE 0 END)         AS d5_paid_cents
    FROM hs_encounter
    GROUP BY local_day, county_key
) agg
  ON fw.obs_date = agg.local_day
 AND fw.county_key = agg.county_key
WHERE fw.obs_date BETWEEN '2018-01-01' AND '2020-04-30';

-- -----------------------------------------------------------------------------
-- 7. MẪU PHÂN QUYỀN TÀI KHOẢN CHỈ ĐỌC (READ-ONLY LEAST PRIVILEGE) CHO BACKEND
-- -----------------------------------------------------------------------------
-- CREATE USER IF NOT EXISTS 'hs_readonly'@'127.0.0.1' IDENTIFIED BY 'Thay_Mat_Khau_Manh_Tai_Day';
-- GRANT SELECT ON synthea_healthcare_dw.hs_snapshot   TO 'hs_readonly'@'127.0.0.1';
-- GRANT SELECT ON synthea_healthcare_dw.hs_calendar   TO 'hs_readonly'@'127.0.0.1';
-- GRANT SELECT ON synthea_healthcare_dw.hs_encounter  TO 'hs_readonly'@'127.0.0.1';
-- GRANT SELECT ON synthea_healthcare_dw.hs_day        TO 'hs_readonly'@'127.0.0.1';
-- GRANT SELECT ON synthea_healthcare_dw.hs_day_org    TO 'hs_readonly'@'127.0.0.1';
-- GRANT SELECT ON synthea_healthcare_dw.hs_day_county TO 'hs_readonly'@'127.0.0.1';
-- FLUSH PRIVILEGES;

-- -----------------------------------------------------------------------------
-- 8. TRUY VẤN ĐỐI SOÁT NGHIỆM THU SAU KHI TẠO VIEW (D01, D02, D04, D06)
-- -----------------------------------------------------------------------------
SELECT
    COUNT(*)                  AS days_observed,     -- Kỳ vọng: 851
    SUM(total_n)              AS total_encounters,  -- Kỳ vọng: 57735
    SUM(intake_n)             AS d5_intake_total,   -- Kỳ vọng: 7754
    SUM(respiratory_n)        AS d5_respiratory     -- Kỳ vọng: 3436
FROM hs_day;

SELECT
    local_day, total_n, intake_n, ip_n, uc_n, er_n,
    d5_people, d5_orgs, covid_d5_n, covid_all_n,
    ROUND(d5_claim_cents / 100.0, 2) AS d5_claim_usd,
    ROUND(d5_paid_cents  / 100.0, 2) AS d5_paid_usd,
    ROUND(d5_paid_cents * 100.0 / NULLIF(d5_claim_cents, 0), 2) AS kpi13_pct
FROM hs_day
WHERE local_day = '2020-03-08';
