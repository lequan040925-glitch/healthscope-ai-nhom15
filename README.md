# HealthScope AI · Nhóm 15 Healthcare (DW & BI)

**Lớp ứng dụng thông minh hỗ trợ hỏi đáp dữ liệu tiếng Việt, điều tra ngày bất thường, mô phỏng năng lực tiếp nhận và xuất báo cáo điều hành trên Kho dữ liệu Y tế Synthea™ × Open-Meteo (Massachusetts).**

---

## 1. Cách mở và trình diễn nhanh nhất (2 chế độ)

### Chế độ A — Chạy đầy đủ Backend REST API + AI Function Calling + Xuất Word `.docx` (Khuyến nghị)
Chỉ cần nhấn đúp vào tệp:
- **`Start-HealthScope.bat`** *(hoặc mở PowerShell gõ `py -3 run.py`)*
- Trình duyệt sẽ tự động mở **`http://127.0.0.1:8100/`** (không cần cài thêm bất kỳ thư viện ngoài nào; nếu muốn bật gọi trực tiếp Google Gemini Function Calling, bấm nút **Cấu hình & Từ điển KPI** ở góc phải trên cùng và dán Gemini API Key vào RAM phiên chạy).

### Chế độ B — Dự phòng ngoại tuyến 100% (Mở trực tiếp trên máy chiếu không cần mạng / không cần Python)
- Nhấn đúp mở thẳng **`01_Demo_HealthScope.html`** bằng Chrome hoặc Edge.
- Toàn bộ `851` ngày dữ liệu đã đối soát, bộ hiểu ngôn ngữ tiếng Việt cục bộ, Ngăn Kiểm chứng SQL, Mô phỏng Phương án A/B và In PDF A4 đều hoạt động tức thì.

---

## 2. Cấu trúc thư mục bàn giao hoàn chỉnh

| Tệp / Thư mục | Vai trò |
|---|---|
| `Start-HealthScope.bat` / `run.py` | Khởi chạy máy chủ Web + REST API tại `http://127.0.0.1:8100` |
| `01_Demo_HealthScope.html` | Giao diện ứng dụng Web 4 phân hệ (tự động kết nối `/api/v1/*` hoặc chạy độc lập ngoại tuyến) |
| `02_Thiet_ke_HealthScope.html` / `THIET_KE.md` | Tài liệu đặc tả kiến trúc, hợp đồng dữ liệu và kịch bản bảo vệ |
| `03_Bien_ban_Nghiem_thu_HealthScope.html` / `.md` | Biên bản kết quả chạy thật `18/18` điều kiện `D01–D18` và `30/30` câu hỏi `evaluation.json` |
| `04_Muc_3_13_HealthScope_AI_BaoCao_Nhom15.docx` | Nội dung viết sẵn chuẩn định dạng để ghép vào Mục `3.13` báo cáo Word của Nhóm 15 |
| `sql/01_mysql_analytical_views.sql` | Script tạo bảng `hs_snapshot` và 5 view phân tích ẩn danh PII (`hs_calendar`, `hs_encounter`, `hs_day`, `hs_day_org`, `hs_day_county`) trên MySQL 8.0 `synthea_healthcare_dw` |
| `backend/` | Mã nguồn Backend (`catalog.py`, `build_snapshot.py`, `engine.py`, `ai_agent.py`, `docx_export.py`, `server.py`) |
| `storage/healthscope_snapshot.sqlite3` | Kho dữ liệu snapshot SQLite đã ẩn danh PII và khóa đối soát `851` ngày × `14` quận (`11,914` quận-ngày) |
| `tests/run_acceptance.py` & `src/evaluation.json` | Bộ kiểm thử tự động 18 tiêu chí nghiệm thu + 30 câu hỏi đánh giá AI |

---

## 3. Các lệnh tái lập đối soát và kiểm thử

```powershell
# 1. Dựng lại kho snapshot SQLite & giao diện từ CSV gốc đã đối soát (chạy tại thư mục chứa run.py)
py -3 -m backend.build_snapshot "D:\MI-HUST\Kho dữ liệu và kinh doanh thông minh\Prọect"

# 2. Chạy toàn bộ 24 bài kiểm thử D01–D24 và chấm 30 tình huống evaluation.json
py -3 tests/run_acceptance.py
```

---

## 4. Ba mốc số liệu vàng cần nhớ khi bảo vệ (3 phút)

1. **Điều tra ngày đỉnh `08/03/2020`:** `941` tổng lượt khám → **`172` lượt tiếp nhận D5** (`163` nội trú, `6` khám khẩn, `3` cấp cứu; `171` bệnh nhân tại `67` cơ sở). Trung vị 28 ngày trước = `38`, MAD = `19.5`, điểm bất thường `Z = 4.63`. Mức tăng tập trung ở **Nội trú (`+118.86` lượt/ngày)**, trong khi Khám khẩn (`-1.39`) và Cấp cứu (`-0.82`) đều giảm nhẹ.
2. **Tài chính chuẩn Từ điển KPI:** Trên đúng `172` lượt tiếp nhận ngày `08/03/2020`, phí cấp lượt = **`22,112.18 USD`**, bảo hiểm trả = **`9,859.04 USD`** → **`KPI-13 = 44.59%`** (phân biệt rạch ròi với `KPI-14` chi phí toàn phần `4.12%` toàn nguồn).
3. **Mô phỏng bài toán ngược toàn kỳ `851` ngày:** Để tối đa `15` ngày vượt ngưỡng (khi `g = 0%`), ngưỡng tiếp nhận nguyên nhỏ nhất là **`68 lượt/ngày`** (`14` ngày vượt, `791` lượt vượt; ở mức `67` có `16` ngày vượt do ngày `28/02` và `15/03/2020` cùng đúng `68` lượt). Nếu nhu cầu tăng `+20%/ngày` (`9,261` lượt), ngưỡng tối thiểu tăng lên **`82 lượt/ngày`**.
