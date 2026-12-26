"""Semantic Layer & KPI Catalog for HealthScope AI (Nhóm 15 Healthcare)."""

SNAPSHOT_ID = "nhom15-201801-202004-v1"
METRIC_VERSION = "NHOM15-KPI-v1.0"
PERIOD_START = "2018-01-01"
PERIOD_END = "2020-04-30"
OBSERVED_DAYS = 851
OBSERVED_COUNTY_DAYS = 11914
TIMEZONE_NAME = "America/New_York"

KPI_CATALOG = [
    {
        "metric_id": "D5-INTAKE",
        "name": "Lượt tiếp nhận cấp tính & nội trú (Phạm vi D5)",
        "unit": "lượt",
        "grain": "1 lượt khám (encounter)",
        "default_scope": "01/01/2018 – 30/04/2020 (851 ngày, giờ America/New_York)",
        "numerator": "COUNT(encounter_key) với class_code IN ('inpatient', 'emergency', 'urgentcare')",
        "denominator": "Không áp dụng (phép đếm sự kiện)",
        "reference_value": "7,754 lượt (trên 57,735 tổng lượt khám cùng kỳ)",
        "dashboard_link": "D5 – Mùa vụ & Dự báo",
        "notes": "Đếm sự kiện tiếp nhận, không đồng nhất với số bệnh nhân duy nhất hoặc số giường bệnh."
    },
    {
        "metric_id": "D5-PEOPLE",
        "name": "Bệnh nhân duy nhất trong nhóm tiếp nhận",
        "unit": "người",
        "grain": "Kỳ hoặc ngày đang xét",
        "default_scope": "Theo ngày hoặc kỳ được chọn (COUNT DISTINCT patient_key)",
        "numerator": "COUNT(DISTINCT patient_key) với is_d5 = 1",
        "denominator": "Không áp dụng",
        "reference_value": "Ngày đỉnh 08/03/2020: 171 người (trong 172 lượt tiếp nhận)",
        "dashboard_link": "D1 / D2 / D5",
        "notes": "Không cộng số người duy nhất của từng ngày để suy ra tổng tháng/năm."
    },
    {
        "metric_id": "KPI-13",
        "name": "Tỷ lệ bảo hiểm chi trả trên phí cấp lượt khám",
        "unit": "%",
        "grain": "1 lượt khám (encounter header)",
        "default_scope": "Cấp lượt khám (chưa cộng bảng con thuốc, thủ thuật, tiêm chủng)",
        "numerator": "SUM(PAYER_COVERAGE) cấp lượt khám",
        "denominator": "SUM(TOTAL_CLAIM_COST) cấp lượt khám (trả null nếu mẫu số = 0)",
        "reference_value": "Toàn nguồn 10 năm: 49.46% (~49.5%) · Ngày 08/03/2020 (D5): 44.59% ($9,859.04 / $22,112.18)",
        "dashboard_link": "D3 – Viện phí & Bảo hiểm",
        "notes": "Dùng TOTAL_CLAIM_COST cấp lượt theo Từ điển KPI nhóm, không dùng nhầm BASE_ENCOUNTER_COST. Phần chênh lệch không đồng nghĩa tiền đã thực thu."
    },
    {
        "metric_id": "KPI-14",
        "name": "Tỷ lệ bảo hiểm chi trả trên chi phí toàn phần",
        "unit": "%",
        "grain": "Gộp về 1 lượt khám trước khi cộng (chống nhân bội 1–N)",
        "default_scope": "Toàn bộ chi phí lượt khám + thủ thuật + thuốc + tiêm chủng",
        "numerator": "SUM(payer_coverage_encounter + payer_coverage_medications)",
        "denominator": "SUM(total_claim_cost + proc_base_cost + med_total_cost + imm_base_cost)",
        "reference_value": "Toàn nguồn 10 năm: 4.12% (~4.1%) · Ngày 08/03/2020 (D5): 0.29% ($9,859.04 / $3,384,588.93)",
        "dashboard_link": "D1 / TT – Tooltip",
        "notes": "Phải phân biệt rõ với KPI-13 (49.5%) trước khi trả lời câu hỏi về bảo hiểm chi trả."
    },
    {
        "metric_id": "KPI-06",
        "name": "Tỷ lệ tái nhập viện trong 30 ngày",
        "unit": "%",
        "grain": "1 lượt xuất viện nội trú gốc (index inpatient discharge)",
        "default_scope": "Lượt nội trú gốc có STOP <= mốc cuối nguồn trừ 30×24 giờ (27/05/2020 UTC)",
        "numerator": "Số lượt nội trú gốc có lượt nội trú tiếp theo của cùng người bắt đầu trong (0, 30×24h] sau STOP",
        "denominator": "Số lượt nội trú gốc đủ 30×24 giờ theo dõi",
        "reference_value": "Toàn nguồn: 1,789 / 9,516 = 18.80%",
        "dashboard_link": "D2 – Vận hành & DT – Chi tiết",
        "notes": "Loại các lượt cuối kỳ chưa đủ 30 ngày theo dõi khỏi mẫu số; tính theo UTC để không lệch giờ DST."
    },
    {
        "metric_id": "KPI-07",
        "name": "Bệnh nhân COVID-19 xác nhận (SNOMED-CT)",
        "unit": "người",
        "grain": "1 bệnh nhân duy nhất trong bảng chẩn đoán conditions",
        "default_scope": "Toàn nguồn chẩn đoán lâm sàng",
        "numerator": "COUNT(DISTINCT patient_key) với SNOMED CODE = '840539006'",
        "denominator": "Không áp dụng",
        "reference_value": "8,820 bệnh nhân xác nhận (tách riêng 9,106 người mang mã nghi ngờ 840544004)",
        "dashboard_link": "D1 – Tổng quan",
        "notes": "Khác hoàn toàn với D5-COVID-TEXT (đếm lượt khám có từ khóa 'COVID' trong mô tả)."
    },
    {
        "metric_id": "D5-COVID-TEXT",
        "name": "Lượt khám có mô tả liên quan COVID",
        "unit": "lượt",
        "grain": "1 lượt khám (encounter)",
        "default_scope": "Kỳ D5 01/01/2018 – 30/04/2020",
        "numerator": "COUNT(encounter_key) có DESCRIPTION hoặc REASONDESCRIPTION chứa 'covid'",
        "denominator": "Tổng lượt trong tập đang xét (172 lượt D5 hoặc 941 mọi loại ngày 08/03/2020)",
        "reference_value": "Ngày 08/03/2020: 161 / 172 lượt tiếp nhận D5 (162 / 941 mọi loại khám)",
        "dashboard_link": "D5 – Mùa vụ",
        "notes": "Phép đếm theo văn bản mô tả (gồm cả ca tầm soát/nghi ngờ), không gọi là bệnh nhân COVID đã xác nhận."
    },
    {
        "metric_id": "D5-RESP",
        "name": "Lượt hô hấp theo mùa (trừ mô tả COVID)",
        "unit": "lượt",
        "grain": "1 lượt khám hoặc trung bình trên 1 quận-ngày (lượt/quận-ngày)",
        "default_scope": "851 ngày × 14 quận = 11,914 quận-ngày",
        "numerator": "Lượt khớp từ khóa hô hấp và không chứa từ khóa 'covid'",
        "denominator": "COUNT(quận-ngày) khi so sánh giữa các nhóm nhiệt độ",
        "reference_value": "3,436 lượt toàn kỳ (0.242 – 0.359 lượt/quận-ngày theo nhóm nhiệt)",
        "dashboard_link": "D5 – Mùa vụ",
        "notes": "Dùng để mô tả bối cảnh thời tiết theo quận cư trú, không suy ra quan hệ nhân quả."
    },
    {
        "metric_id": "KPI-19",
        "name": "Ca cần rà soát chất lượng thời gian",
        "unit": "lượt",
        "grain": "1 lượt khám",
        "default_scope": "Tính trên dấu thời gian UTC gốc",
        "numerator": "COUNT(encounter_key) có STOP < START hoặc thời lượng > 30 ngày",
        "denominator": "Tổng số lượt khám",
        "reference_value": "Toàn nguồn: 487 lượt",
        "dashboard_link": "D2 – Vận hành & DT – Chi tiết",
        "notes": "Gắn cờ dq_flag để rà soát, không xóa mù bản ghi gốc."
    }
]

DIMENSIONS = [
    {"id": "local_day", "name": "Ngày địa phương (Massachusetts)", "grain": "YYYY-MM-DD (851 ngày)"},
    {"id": "class_code", "name": "Loại lượt khám", "grain": "inpatient, urgentcare, emergency, outpatient, wellness, ambulatory"},
    {"id": "organization", "name": "Cơ sở y tế tiếp nhận", "grain": "Mã cơ sở (organization_key)"},
    {"id": "county", "name": "Quận cư trú của bệnh nhân (14 quận MA)", "grain": "county_name (gắn với thời tiết Open-Meteo)"},
    {"id": "temp_regime", "name": "Nhóm nhiệt độ trung bình ngày", "grain": "<0°C, 0–10°C, 10–22°C, >=22°C"}
]

COHORTS = [
    {
        "id": "d5_intake",
        "name": "Nhóm tiếp nhận D5 (Nội trú + Khám khẩn + Cấp cứu)",
        "classes": ["inpatient", "urgentcare", "emergency"],
        "total_visits_851d": 7754
    },
    {
        "id": "all_encounters",
        "name": "Mọi loại lượt khám trong kỳ D5",
        "classes": ["inpatient", "urgentcare", "emergency", "outpatient", "wellness", "ambulatory"],
        "total_visits_851d": 57735
    }
]

TOOLS_SPEC = [
    "find_peak",
    "get_day",
    "get_finance",
    "rank_groups",
    "investigate_day",
    "simulate",
    "get_readmission",
    "generate_report"
]
