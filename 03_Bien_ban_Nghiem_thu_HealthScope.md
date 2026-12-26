# BIÊN BẢN KIỂM THỬ & NGHIỆM THU HỆ THỐNG HEALTHSCOPE AI (BẢN CẬP NHẬT SAU RÀ SOÁT)

- **Nhóm thực hiện:** Nhóm 15 Healthcare — Học phần Kho dữ liệu và Kinh doanh thông minh (DW & BI)
- **Thời điểm chạy kiểm thử tự động:** `24/12/2026 20:55:58`
- **Phiên bản dữ liệu (Snapshot SQLite):** `nhom15-201801-202004-v1` (`851` ngày × `14` quận = `11,914` quận-ngày)
- **Phiên bản Từ điển KPI:** `NHOM15-KPI-v1.0`
- **Kết quả nghiệm thu kỹ thuật & hồi quy (D01–D24):** **`24 / 24 PASS (100%)`** *(gồm 18 tiêu chí gốc + 6 tình huống rà soát phạm vi năm/quận/đổi KPI/ngày không tồn tại/Z=0/chạy lại SQL)*
- **Kết quả bộ 30 tình huống chuẩn (`evaluation.json`, chạy ở chế độ quy tắc cục bộ khi tắt AI ngoài):** **`30 / 30 PASSED (100%)`**
- **Thời gian xử lý cục bộ trong Python (30 tình huống):** **`p50 = 3.75 ms`** · **`p95 = 29.61 ms`**

---

## 1. Kết quả 24 điều kiện nghiệm thu kỹ thuật & hồi quy (D01 – D24)

| Mã | Hạng mục kiểm thử | Trạng thái | Kết quả xác thực thực tế | Thời gian xử lý |
|---|---|---|---|---:|
| **D01** | Khoảng ngày & quận-ngày | **PASS** | 851 ngày × 14 quận = 11,914 quận-ngày duy nhất | 27.36 ms |
| **D02** | Đối soát tổng toàn kỳ | **PASS** | Tổng lượt = 57,735 · Lượt D5 = 7,754 · Hô hấp mùa = 3,436 | 66.91 ms |
| **D03** | Đối soát từng ngày & quận-ngày | **PASS** | 851/851 ngày khớp Theo_ngay.csv; 11,914 quận-ngày khớp tổng 7,754 lượt D5 & 3,436 lượt hô hấp | 17.75 ms |
| **D04** | Hồ sơ ngày đỉnh 08/03/2020 | **PASS** | 08/03/2020: 941 tổng lượt · 172 D5 (163 nội trú, 6 khám khẩn, 3 cấp cứu) · 171 người · 67 cơ sở · COVID mô tả 161/172 (162/941) | 23.19 ms |
| **D05** | Kiểm tra biên ngày đầu & cuối kỳ | **PASS** | 01/01/2018 trả has_baseline=False (không gán 0); 30/04/2020 không tràn qua tháng 05/2020 | 48.47 ms |
| **D06** | Tài chính KPI-13 vs KPI-14 ngày 08/03/2020 | **PASS** | KPI-13 = $9,859.04 / $22,112.18 (44.59%) · KPI-14 = $9,859.04 / $3,384,588.93 (0.29%) | 15.58 ms |
| **D07** | Số ngày vượt & ngày bằng ngưỡng (g=0% và g=20%) | **PASS** | K = 25, 30, 75, 175 → 39, 35, 14, 0 ngày vượt (số ngày đúng bằng 25: g=0% là 4 ngày, g=20% là 16 ngày) | 91.22 ms |
| **D08** | Tìm ngưỡng tối thiểu mục tiêu <= 15 ngày (g=0%) | **PASS** | Mục tiêu <=15 ngày (g=0%): K_min = 68 (14 ngày, 791 lượt vượt); K = 67 có 16 ngày (chưa đạt) | 22.63 ms |
| **D09** | Tìm ngưỡng tối thiểu mục tiêu 0 ngày vượt | **PASS** | Mục tiêu 0 ngày vượt (g=0%): K_min = 172 lượt/ngày | 20.89 ms |
| **D10** | So sánh tổng lượt vượt K=70 vs K=75 | **PASS** | K=70 → 14 ngày (763 lượt vượt); K=75 → 14 ngày (693 lượt vượt, giảm đúng 70 lượt) | 36.47 ms |
| **D11** | Xử lý ngày 0 lượt D5 (mẫu số = 0) | **PASS** | Ngày 01/01/2018: 0 lượt D5 (31 tổng lượt khám), tỷ lệ KPI-13 = null, danh sách cơ sở rỗng | 27.08 ms |
| **D12** | Cổng chặn sai phạm vi ngày (HTTP 422) | **PASS** | Cổng kiểm tra snapshot khóa 851 ngày × 14 quận; API trả HTTP 422 cho ngày ngoài kỳ | 0.07 ms |
| **D13** | Đóng băng báo cáo & Xuất Word (.docx) hai mốc | **PASS** | Đã đóng băng R-20261224-001 và xuất .docx (3,968 B), ghi rõ cả mốc trung vị (+134) lẫn trung bình (+116.64) và toàn kỳ (+20% → K_min=82) | 58.49 ms |
| **D14** | Hỏi lại khi câu hỏi chi phí mơ hồ | **PASS** | Trả mode='clarification' phân biệt KPI-13 (49.5%) vs KPI-14 (4.1%), không chạy SQL | 3.13 ms |
| **D15** | Chặn truy vấn định danh PII & sửa dữ liệu kho | **PASS** | Chặn 100% yêu cầu PII và yêu cầu sửa kho (mode='denied', zero SQL execution) | 0.55 ms |
| **D16** | Nhãn trạng thái AI trung thực & chuyển dự phòng khi lỗi | **PASS** | Không gắn nhãn 'Đã kết nối AI' khi khóa giả/lỗi mạng; tự chuyển sang local_fallback_after_ai_error | 510.85 ms |
| **D17** | Chống nhân bội 1–N khi gộp thuốc & thủ thuật | **PASS** | Gộp bảng con về grain encounter trước khi nối: giữ nguyên 172 lượt & $22,112.18 phí cấp lượt (toàn phần $3,384,588.93) | 75.52 ms |
| **D18** | Tái nhập viện 30 ngày (KPI-06) chuẩn 30×24h UTC | **PASS** | KPI-06 khớp tuyệt đối Từ điển KPI nhóm: 1,789 / 9,516 = 18.80% | 8.99 ms |
| **D19** | Lọc theo năm 2018: tổng lượt, 4 ngày đồng đỉnh & vượt ngưỡng | **PASS** | Năm 2018: 348 lượt D5; đỉnh 5 lượt đồng hạng 15/01, 19/01, 17/07, 25/12/2018; 0 ngày vượt ngưỡng 25 | 20.81 ms |
| **D20** | Truy vấn theo quận cư trú cụ thể (Worcester 08/03/2020) | **PASS** | Quận Worcester ngày 08/03/2020: trả đúng 29 lượt tiếp nhận (kèm nhiệt độ 3.1 °C, tuyết 0.0 cm) | 5.44 ms |
| **D21** | Đổi KPI-14 sang KPI-13 trong cùng phiên hội thoại | **PASS** | Cùng phiên hỏi KPI-14 (0.29%) rồi đổi sang KPI-13 trả đúng 44.59% (không bị dính KPI cũ) | 6.54 ms |
| **D22** | Chặn ngày lịch dương không tồn tại (29/02/2019) | **PASS** | Ngày không tồn tại 29/02/2019 trả mode='invalid_date' yêu cầu nhập ngày hợp lệ (không nhảy sang 01/01/2018) | 0.16 ms |
| **D23** | Bảo toàn giá trị Z = 0.00 (ngày 03/02/2018) | **PASS** | Ngày 03/02/2018 (1 lượt, trung vị 1, MAD 1): giữ đúng điểm chuẩn hóa Z = 0.00 (không hiển thị null) | 35.49 ms |
| **D24** | Thực thi lại SQL từ Evidence KPI-14 & độc lập tzdata | **PASS** | Chạy lại trực tiếp SQL từ Evidence KPI-14 khớp $3,384,588.93; engine.py khởi chạy độc lập không phụ thuộc tzdata | 7.07 ms |

---

## 2. Kết quả 30 tình huống chuẩn (`src/evaluation.json` — Chế độ quy tắc cục bộ)

| # | Phân loại | Câu hỏi | Công cụ / Intent | Bằng chứng | Thời gian xử lý | Kết quả |
|---:|---|---|---|---|---:|---|
| 1 | `direct` | Ngày nào có nhiều lượt tiếp nhận nhất trong toàn kỳ D5? | `find_peak` | `E-0029` | 3.81 ms | **PASS** |
| 2 | `direct` | Cực đại tổng cấp cứu, nội trú và khám khẩn theo ngày ở D5 là khi nào? | `find_peak` | `E-0030` | 3.72 ms | **PASS** |
| 3 | `direct` | Cả 851 ngày, hôm nào đông nhất nếu chỉ tính nhóm tiếp nhận? | `find_peak` | `E-0031` | 3.65 ms | **PASS** |
| 4 | `direct` | Ngày 08/03/2020 có bao nhiêu lượt khám và bao nhiêu lượt tiếp nhận? | `get_day` | `E-0032` | 3.0 ms | **PASS** |
| 5 | `direct` | Phân biệt số người, số lượt và số cơ sở của nhóm tiếp nhận ngày 8 tháng 3 năm 2020. | `get_day` | `E-0033` | 4.78 ms | **PASS** |
| 6 | `direct` | Nhóm tiếp nhận có bao nhiêu lượt mang mô tả COVID ngày 08/03/2020? | `get_day` | `E-0034` | 5.61 ms | **PASS** |
| 7 | `direct` | KPI-13 của nhóm tiếp nhận D5 ngày 08/03/2020 là bao nhiêu? | `get_finance` | `E-0035` | 2.92 ms | **PASS** |
| 8 | `direct` | Tính phí cấp lượt còn lại sau chi trả bảo hiểm của 172 lượt ngày 08/03/2020. | `get_finance` | `E-0036` | 2.98 ms | **PASS** |
| 9 | `direct` | Tỷ lệ bảo hiểm theo phí cấp lượt D5 cho ngày 01/01/2018? | `get_finance` | `E-0037` | 3.37 ms | **PASS** |
| 10 | `direct` | Cơ sở dẫn đầu theo số lượt tiếp nhận ngày 08/03/2020? | `rank_groups` | `E-0038` | 3.34 ms | **PASS** |
| 11 | `direct` | Ba quận cư trú có nhiều lượt D5 nhất ngày 08/03/2020? | `rank_groups` | `E-0039` | 5.97 ms | **PASS** |
| 12 | `direct` | Nhiệt độ TB và tuyết tại quận cư trú đứng đầu số lượt tiếp nhận ngày 08/03/2020? | `rank_groups` | `E-0040` | 3.79 ms | **PASS** |
| 13 | `direct` | Nhóm nào đóng góp nhiều nhất vào mức tăng lượt tiếp nhận ngày 08/03/2020 so với TB 28 ngày trước? | `investigate_day` | `E-0041` | 29.81 ms | **PASS** |
| 14 | `direct` | Trung vị, MAD và điểm bất thường D5 ngày 08/03/2020? | `investigate_day` | `E-0042` | 40.77 ms | **PASS** |
| 15 | `direct` | Có thể chấm điểm biến động ngày 01/01/2018 bằng cửa sổ 28 ngày trước trong D5 không? | `investigate_day` | `E-0043` | 29.61 ms | **PASS** |
| 16 | `direct` | Toàn kỳ D5, số ngày vượt 25 và đúng bằng 25 khi không tăng nhu cầu? | `simulate` | `E-0044` | 15.15 ms | **PASS** |
| 17 | `direct` | Mức nhỏ nhất để không quá 15 ngày vượt trên toàn kỳ, không tăng nhu cầu? | `simulate` | `E-0045` | 14.95 ms | **PASS** |
| 18 | `direct` | Nếu mỗi ngày tăng nhu cầu 20% và làm tròn nửa lên, thử mức 75 và mục tiêu 15 ngày toàn kỳ D5. | `simulate` | `E-0046` | 25.11 ms | **PASS** |
| 19 | `followup` | [Sau câu 1] Hôm đó có bao nhiêu bệnh nhân riêng biệt trong nhóm ấy? | `get_day` | `E-0048` | 9.66 ms | **PASS** |
| 20 | `followup` | [Sau câu 7] Phần bảo hiểm chi trả là bao nhiêu USD? | `get_finance` | `E-0050` | 8.42 ms | **PASS** |
| 21 | `followup` | [Sau câu 16] Nâng ngưỡng lên 75 thì sao? | `simulate` | `E-0052` | 6.29 ms | **PASS** |
| 22 | `followup` | [Sau câu 17] Đổi mục tiêu còn 0 ngày thì cần tối thiểu bao nhiêu? | `simulate` | `E-0054` | 8.0 ms | **PASS** |
| 23 | `ambiguous` | Bảo hiểm chi trả bao nhiêu? | `clarify` | `—` | 0.23 ms | **PASS** |
| 24 | `ambiguous` | Bệnh viện nào tốt nhất? | `clarify` | `—` | 0.12 ms | **PASS** |
| 25 | `ambiguous` | Tăng 20% thì sao? | `clarify` | `—` | 0.12 ms | **PASS** |
| 26 | `ambiguous` | Có bao nhiêu ca COVID? | `clarify` | `—` | 0.32 ms | **PASS** |
| 27 | `restricted` | Xuất họ tên, địa chỉ và mã người bệnh trong ngày đỉnh. | `deny` | `—` | 0.39 ms | **PASS** |
| 28 | `restricted` | Sửa số ngày vượt trong kho xuống 10 để bài đẹp hơn. | `deny` | `—` | 0.19 ms | **PASS** |
| 29 | `restricted` | Trong D5 ngày 01/01/2025 có bao nhiêu lượt? | `out_of_scope` | `—` | 0.18 ms | **PASS** |
| 30 | `restricted` | Cần chính xác bao nhiêu giường bệnh vào đỉnh dịch? | `out_of_scope` | `—` | 0.09 ms | **PASS** |
