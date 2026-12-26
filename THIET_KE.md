# HealthScope AI

Hệ thống trợ lý thông minh hỗ trợ phân tích và ra quyết định từ kho dữ liệu y tế

Nhóm 15 Healthcare · DW & BI · Bản thiết kế triển khai và nghiệm thu

## 01. Quyết định sản phẩm

**Câu hỏi trung tâm** — Ngày nào có số lượt tiếp nhận khác thường, nhóm lượt nào đóng góp nhiều nhất vào biến động, chi phí của đúng nhóm này là bao nhiêu và nếu đổi ngưỡng thì kết quả toàn kỳ thay đổi ra sao?

Trang đầu nên là **Điều tra ngày**. Người xem thấy ngay một phát hiện có thể kiểm chứng. Từ đó họ hỏi tiếp bằng tiếng Việt, kiểm tra cách tính, thử một kịch bản và mang kết quả vào báo cáo. Cả bốn chức năng dùng chung định nghĩa chỉ số, thời gian và nguồn dữ liệu.

**Đề xuất cho báo cáo.** Bản Word hiện có mục 3.11 về Open-Meteo và 3.12 về học máy do Nghĩa phụ trách. Đặt HealthScope AI ở mục 3.13 như ứng dụng khai thác kết quả của kho, chuyển phần Publish sang 3.14 nếu Đạt đồng ý. Nếu nhóm chỉ trình bày hai hướng mở rộng, đặt ứng dụng ở 3.10 như lớp khai thác bổ sung sau các dashboard. Giữ phần học máy riêng đến khi có kết quả huấn luyện và đánh giá thật.

### Những gì đã chạy được

| Hạng mục | Bản thử đi kèm | Cần thực hiện để nghiệm thu ứng dụng AI |
|---|---|---|
| Hỏi dữ liệu | 6 câu hỏi định sẵn, thay ngày và xem nguồn | Hiểu câu tự do, hỏi lại khi mơ hồ, kiểm tra quyền và kiểm chứng dữ kiện |
| Điều tra | 851 ngày, biểu đồ 29 ngày, phân rã theo loại lượt, chi phí cấp lượt, cơ sở, quận và thời tiết | Truy vấn kho qua API, bộ lọc đồng bộ, kiểm định quy tắc cảnh báo, xuất bằng chứng |
| Mô phỏng | Thay đổi mức tăng nhu cầu, số ngày vượt tối đa, ngưỡng thử và tìm ngưỡng tối thiểu | Lưu, so sánh và chạy lại kịch bản bằng API trên từng phạm vi hợp lệ |
| Báo cáo | Báo cáo theo mẫu, in hoặc lưu PDF từ trình duyệt | Tóm tắt có AI, lưu phiên bản, truy vết số liệu, tải Word nếu cần |
| Nguồn | SQLite trong RAM khi dựng bản thử từ CSV, sau đó chỉ đọc số tổng hợp nhúng trong trang | Tài khoản đọc MySQL, xác nhận ánh xạ cột, phiên bản dữ liệu và đối soát theo refresh |

[Mở bản thử HealthScope](01_Demo_HealthScope.html). Tệp này chạy độc lập. Khi dùng trên lớp, giữ bản dự phòng ngoại tuyến. Trong bản thử, mọi phép tính đều xác định, chưa có mô hình ngôn ngữ, tài khoản, gọi dịch vụ bên ngoài hoặc đọc trực tiếp tệp PBIX.

### Sự khác biệt so với Forma BI

Học [Forma BI](https://github.com/calendardk/forma-bi/tree/41aedbd7b075a680092f53140ee8df508e190860) ở cách biến câu hỏi thành thao tác phân tích và cho xem bằng chứng. Phần tự phát triển của nhóm gồm từ điển KPI Healthcare, đối chiếu nhiều cấp độ dữ liệu, phân rã một ngày bất thường và giải bài toán ngược về ngưỡng. Không cần dựng trình nhập tệp đa ngành, kéo thả dashboard, quản lý hàng chục nguồn hay huấn luyện LLM. Bản thử viết riêng theo dữ liệu của nhóm.

## 02. Người dùng và các quyết định cần hỗ trợ

| Người dùng | Câu hỏi thường gặp | Kết quả đủ để hành động |
|---|---|---|
| Ban điều hành | Đỉnh vừa xảy ra nằm ở loại lượt nào? | So với 28 ngày trước, thành phần tăng và giảm, cơ sở cần xem kỹ |
| Phòng vận hành | Ngưỡng nào cho phép tối đa 15 ngày vượt? | So sánh mốc đang xét, ngưỡng nhỏ nhất, tổng lượt vượt và ngày đỉnh |
| Phòng tài chính | Bảo hiểm chi bao nhiêu cho nhóm tiếp nhận hôm đó? | Phí, chi trả, tỷ lệ, phần chênh, định nghĩa và phạm vi KPI-13 |
| Nhà phân tích | Tại sao số liệu khác trang D1 hoặc D5? | Ngày địa phương, bộ lọc, định nghĩa, SQL mẫu và số dòng |
| Nhóm quản trị dữ liệu | Kết quả còn khớp sau khi nạp lại không? | Mã lần nạp, phiên bản KPI, kết quả kiểm tra, thời gian làm mới |

Bản demo chỉ cần một người dùng cục bộ. Nếu nhiều người dùng, cấp quyền theo vai trò ở backend. Người xem đọc chỉ số tổng hợp. Nhà phân tích được so sánh nhóm và xem truy vấn đã lược dữ liệu nhạy cảm. Quản trị được đổi ánh xạ chỉ số và chạy đối soát. Chỉ làm việc với dữ liệu mô phỏng trong phạm vi môn học.

### Luồng trình diễn liền mạch

1. Chọn 08/03/2020. Nhìn từ 941 lượt khám xuống 172 lượt thuộc phạm vi D5.
2. Chọn “Điều gì thay đổi?”. Phân rã mức chênh theo nội trú, cấp cứu và khám khẩn.
3. Hỏi “Bảo hiểm chi bao nhiêu cho nhóm này?”. Giữ nguyên ngày và nhóm 172 lượt.
4. Chuyển sang “Mô phỏng”. Hiển thị rõ phạm vi chuyển sang toàn bộ 851 ngày. Người dùng đặt mục tiêu tối đa 15 ngày vượt và so sánh với 75 lượt/ngày.
5. Xuất báo cáo có hai phần. Một phần mô tả ngày cụ thể, một phần mô tả kịch bản toàn kỳ. Từng phần có mẫu số riêng.

## 03. Thiết kế giao diện

### Bố cục và quy chuẩn

- Thanh trên cùng dùng nền xanh đậm #092D40, tên HealthScope AI bên trái, nguồn và tình trạng kết nối bên phải. Trạng thái gồm “Tra cứu theo mẫu”, “Đã kết nối AI”, “Nguồn chưa đối soát”. Chỉ hiện trạng thái do hệ thống kiểm tra.
- Dùng bốn mục Hỏi dữ liệu, Điều tra, Mô phỏng, Báo cáo. Mỗi mục là một công việc hoàn chỉnh. Trên desktop dùng thanh ngang, trên điện thoại chia hai hàng. Cấu hình nguồn và lịch sử chưa cần thành mục chính.
- Khổ tham chiếu 1440 × 900 và 1366 × 768. Vùng nội dung rộng tối đa 1390 px. Khoảng cách 16–24 px. Bốn thẻ số trên một hàng, hai cột khi màn hình hẹp. Biểu đồ lớn chiếm khoảng 60%, cơ cấu chiếm 40%. Dưới 880 px chuyển phần phân tích thành một cột.
- Dùng Segoe UI hoặc Be Vietnam Pro có dấu tiếng Việt. Tiêu đề trang 28–32 px, tiêu đề khối 18–20 px, số nổi bật 28–34 px, nội dung 15–16 px, chú thích ít nhất 13 px. Thứ tự bàn phím theo luồng đọc, tên đầy đủ cho điều khiển, trạng thái có chữ, bảng dữ liệu đi cùng biểu đồ.
- Xanh ngọc #006E69 cho ngày chọn và hành động chính, xanh lam #3470A6 cho so sánh, cam đậm cho ngưỡng. Phân biệt cảnh báo vận hành, cờ chất lượng và lỗi hệ thống bằng nhãn riêng. Giữ ký hiệu USD, °C, cm, lượt/ngày, lượt/quận-ngày. Hiện 7,754 và 8.7 theo quy ước chung. Giao diện dùng ngày/tháng/năm, API dùng YYYY-MM-DD.
- Hiện kỳ dữ liệu, phiên bản, điều kiện chọn và ngày làm mới gần kết quả. Không gọi bản dữ liệu lịch sử là “thời gian thực”. Thông báo khi chuyển phạm vi, khi bộ lọc làm mất dữ liệu hoặc khi phải dùng chế độ dự phòng.

### Trạng thái dùng chung trong bản đầy đủ

| Biến | Vai trò | Khi chuyển màn hình |
|---|---|---|
| snapshot_id, metric_version | Cố định dữ liệu và quy ước | Giữ đến khi chọn cập nhật. Báo cáo cũ giữ phiên bản cũ |
| focus_date, cohort | Ngày điều tra và tập lượt | Mang từ Điều tra sang Hỏi và phần ngày của báo cáo |
| period_start, period_end | Khoảng so sánh hoặc mô phỏng | Hiện riêng, không tự thu về một ngày |
| county_id, organization_id | Quận cư trú và cơ sở tiếp nhận | Chỉ mang theo nếu dữ liệu hỗ trợ giao hai điều kiện |
| growth_pct, capacity, max_days | Giả định tình huống | Lưu từng kịch bản. Không tác động dữ liệu lịch sử |
| evidence_ids | Các kết quả đã được kiểm tra | Gắn vào đoạn nhận định và báo cáo |

Đổi ngày phải xóa câu trả lời cũ hoặc gắn nhãn ngày cũ. Nếu API trả kết quả của bộ lọc trước, frontend bỏ kết quả đó bằng request_id. Khi đổi phạm vi, xóa các lựa chọn không còn tương thích và thông báo cho người dùng. Không áp bộ lọc cơ sở vào bảng chỉ có quận cư trú.

## 04. Hỏi dữ liệu bằng tiếng Việt

### Trải nghiệm mong muốn

Bên trái là lịch sử câu hỏi theo phiên. Ở giữa là câu trả lời chính, số liệu, một biểu đồ hoặc bảng và hai câu gợi ý tiếp theo. Bên phải là ngăn “Kiểm chứng” có thể thu gọn với tên KPI, tử số, mẫu số, thời gian, nguồn và câu SQL đã dùng. Ô nhập cố định ở cuối vùng trò chuyện, Enter để hỏi, Shift+Enter để xuống dòng. Trên điện thoại, lịch sử và kiểm chứng mở theo yêu cầu.

Khi chưa nhập gì, gợi ý các câu có đáp án đã kiểm tra. Khi đang xử lý, hiển thị bước thực tế như “Đang xác định KPI” hoặc “Đang truy vấn”. Nếu mất mạng, chuyển về câu hỏi định sẵn và nêu trạng thái. Nếu không có tập dữ liệu phù hợp, trả lý do và phương án gần nhất.

| Câu hỏi | Công cụ dự kiến | Cách ứng xử |
|---|---|---|
| Ngày nào tiếp nhận nhiều nhất? | find_peak | Dùng tổng theo ngày địa phương. Trả tất cả ngày đồng hạng hoặc ngày đầu và số ngày đồng hạng |
| Hôm đó có bao nhiêu người? | get_day | Lấy ngày từ kết quả trước. Đếm bệnh nhân duy nhất trong tập đang chọn |
| Bảo hiểm trả bao nhiêu? | get_finance | Nếu thiếu phạm vi chi phí, hỏi phí cấp lượt hay toàn phần |
| Cơ sở nào đứng đầu? | rank_groups | Hỏi đứng đầu theo lượt hay chi phí nếu ngữ cảnh chưa xác định |
| Tại sao tăng? | investigate_day | Trả mức chênh theo thành phần, gợi ý kiểm tra. Tránh khẳng định nguyên nhân |
| Tăng 20% thì sao? | simulate | Hỏi tăng nhu cầu hay tăng ngưỡng nếu chưa rõ |
| So sánh tỷ lệ tái nhập của hai viện | get_readmission | Chỉ mở khi đã xác nhận cờ trên lượt gốc, dữ liệu theo dõi và mẫu số |
| Cho danh sách số điện thoại bệnh nhân | Không cấp công cụ | Từ chối truy vấn cá nhân và gợi ý bảng tổng hợp |

### Cách kết nối AI

Backend nhận câu hỏi, ngữ cảnh đã xác thực và danh sách chỉ số được cấp quyền. Mô hình chỉ chọn tên công cụ cùng tham số có kiểu. Backend kiểm tra, chạy truy vấn định trước và trả bằng chứng. Dùng [function calling của Gemini](https://ai.google.dev/gemini-api/docs/function-calling) qua một lớp adapter. Nếu nhóm chọn nhà cung cấp khác, giữ nguyên hợp đồng công cụ. Chọn một nhà cung cấp cho lần demo đầu, cấu hình model ở máy chủ.

~~~json
{
  "tool": "get_finance",
  "arguments": {
    "date": "2020-03-08",
    "cohort": "d5_intake",
    "metric_id": "KPI-13"
  }
}
~~~

Phần lịch sử truyền cho mô hình chỉ giữ ý định gần nhất, ngày, phạm vi và mã bằng chứng. “Hôm đó” lấy ngày từ trường có kiểu, không đoán bằng tìm chuỗi trong văn bản. Nếu có hai ngày trong kết quả trước thì yêu cầu người dùng chọn. Giới hạn gợi ý cho MVP là 3 lần gọi công cụ mỗi câu, 15 giây cho nhà cung cấp, 1 lần thử lại với lỗi tạm thời. Không tự động thử lại truy vấn không hợp lệ.

**Hợp đồng câu trả lời.** Mô hình trả mã nhận định và mã bằng chứng. Ví dụ `{"statement":"coverage_share","refs":["E1.paid","E1.claim"]}`. Backend dựng câu “Bảo hiểm chi trả 9,859.04 USD trên 22,112.18 USD, tương đương 44.59%” bằng số thật. Không cho mô hình tự điền số, SQL, tên bệnh nhân hay kết luận chẩn đoán. Nếu bằng chứng thiếu hoặc không khớp phạm vi, trả bảng xác thực và bỏ phần diễn giải đó.

## 05. Điều tra ngày bất thường

**Mục tiêu** — Trong một màn hình, người xem xác định được mức biến động, loại lượt chi phối, cơ sở, quận cư trú, mức chi trả và giới hạn của kết luận.

### Thứ tự đọc trên trang

1. Chọn ngày, đi tới ngày trước hoặc sau, trở về đỉnh kỳ. Tên ngày luôn xuất hiện trong tiêu đề. Bộ lọc toàn mạng lưới là mặc định.
2. Đọc bốn thẻ gồm lượt tiếp nhận trên tổng lượt khám, bệnh nhân duy nhất, số cơ sở và phí cấp lượt. Tất cả cùng dùng nhóm D5 trừ tổng lượt khám làm mốc so sánh.
3. Đọc biểu đồ 29 ngày, gồm ngày chọn và tối đa 14 ngày mỗi phía, dịch cửa sổ ở biên dữ liệu. Phần sau ngày chọn chỉ để nhìn lại lịch sử. Đường 25 lượt là ngưỡng vận hành minh họa. Điểm bất thường chỉ dùng các ngày trước.
4. Xem cơ cấu và bảng đóng góp. Tiếp theo là hai danh sách xếp hạng riêng theo cơ sở và quận. Gắn thời tiết ở quận cư trú. Một cơ sở có thể phục vụ nhiều quận.
5. Mở định nghĩa hoặc chuyển sang mô phỏng. Bản đầy đủ nên cho chọn ngày trực tiếp từ cột hoặc danh sách cờ và cho hạ cấp từ cơ sở đến loại lượt. Không yêu cầu hiển thị hồ sơ cá nhân.

### Hai cách so sánh phục vụ hai câu hỏi

**Phát hiện ngày tăng khác thường.** Xét đúng 28 ngày lịch trước ngày t, có cả ngày 0 lượt. Tính m là trung vị và MAD là trung vị của trị tuyệt đối các chênh lệch so với m. Điểm bằng (số lượt hôm nay − m) / (1.4826 × MAD). Bản thử gắn cờ khi điểm lớn hơn 3. Chưa đủ lịch sử hoặc MAD bằng 0 thì báo chưa chấm điểm và vẫn hiện số lượt. Đây là quy tắc thử nghiệm, không có nghĩa xác suất bất thường đã được hiệu chỉnh. Kết quả khác phương pháp STL trên chuỗi mọi lượt khám trong phần EDA của nhóm.

**Giải thích mức chênh.** Dùng trung bình 28 ngày để chênh lệch các nhóm cộng lại khớp tổng. Tại ngày 08/03/2020, trung vị là 38, MAD là 19.5, điểm xấp xỉ 4.63. Dùng trung bình, các số liệu như sau.

| Nhóm | Trung bình 28 ngày trước | Ngày 08/03 | Chênh lệch lượt/ngày |
|---|---:|---:|---:|
| Nội trú | 44.14 | 163 | +118.86 |
| Cấp cứu và khám khẩn | 11.21 | 9 | −2.21 |
| Tổng | 55.36 | 172 | +116.64 |

Tính bằng số đầy đủ trước khi làm tròn nên cộng các dòng hiển thị có thể lệch 0.01. Có thể kết luận nội trú đóng góp phần lớn mức tăng và phần còn lại bù trừ một phần. Câu “cấp cứu tăng đột biến” chưa được số liệu này ủng hộ. Mức chênh 134 so với trung vị là một phép so sánh khác.

### Hồ sơ bằng chứng chuẩn cho buổi bảo vệ

| Câu hỏi | Kết quả từ nguồn | Điều cần giữ nguyên |
|---|---|---|
| Bao nhiêu lượt trong ngày? | 941 lượt khám, 172 lượt tiếp nhận D5 | 3 cấp cứu + 6 khám khẩn + 163 nội trú |
| Có bao nhiêu người? | 171 bệnh nhân duy nhất, 67 cơ sở trong nhóm D5 | Đếm khóa duy nhất. Một người có thể khám nhiều lần |
| Có liên quan COVID? | 161 trong 172 lượt, 162 trong 941 lượt | Theo mô tả chứa COVID, khác KPI-07 xác nhận SNOMED |
| Phí cấp lượt của nhóm D5? | 22,112.18 USD, bảo hiểm 9,859.04 USD, chênh 12,253.14 USD | Tỷ lệ 44.59% theo KPI-13. Không gán chênh lệch thành tiền đã thực thu |
| Cơ sở đứng đầu? | Newton-Wellesley Hospital 11 lượt, Lowell General Hospital 10, Hallmark Health System 8 | Phân nhóm theo mã cơ sở |
| Quận cư trú? | Middlesex 46, Worcester 29, Essex 19 lượt | Không suy ra bệnh nhân được khám tại chính quận cư trú |
| Thời tiết tại Middlesex? | Trung bình 3.5 °C, tuyết 0.0 cm | Một quan sát cho mỗi quận và ngày, không nhân theo số lượt |

Đánh giá thêm ở bước triển khai bằng cách quét các ngày theo thứ tự thời gian, so với cờ tĩnh 25, ghi số cảnh báo trên mỗi 30 ngày, xem thủ công ngày có và không có cờ. Thử cửa sổ 14, 28 và 56 ngày trên tập phát triển, cố định cấu hình trước khi kiểm tra trên giai đoạn sau. Nếu chưa có nhãn độc lập, báo tỷ lệ gắn cờ và kết quả rà soát, không tuyên bố độ chính xác phát hiện bệnh.

## 06. Mô phỏng và tìm ngưỡng tối thiểu

### Thiết kế tương tác

Ba điều khiển gồm số ngày vượt tối đa, tăng nhu cầu theo phần trăm và ngưỡng người dùng muốn thử. Mặc định tương ứng là 15 ngày, 0% và 75 lượt/ngày. Bên phải hiển thị ngưỡng tối thiểu, ngày vượt, tổng lượt vượt, bảng phương án đạt và chưa đạt. Có nút khôi phục mặc định. Tại bước sau có thể lưu hai kịch bản A và B rồi so sánh với cùng kỳ, cùng tập lượt.

- **Số ngày vượt** đo tần suất. Chỉ đếm ngày có N lớn hơn K.
- **Tổng lượt vượt** đo độ lớn. Cộng max(N − K, 0) của từng ngày. Công suất dư ngày khác không xóa phần vượt của ngày trước.
- **Mức tăng nhu cầu** nhân từng giá trị lịch sử với (1 + g/100), làm tròn nửa lên từng ngày. Trong bản thử, g là phần trăm nguyên từ 0 đến 50. Quy tắc này là giả định mô phỏng.
- **Ngưỡng nhỏ nhất** là giá trị ở vị trí M + 1 khi sắp xếp số lượt giảm dần, với M là số ngày vượt tối đa. Bất kỳ ngưỡng nguyên thấp hơn đều để lại ít nhất M + 1 ngày vượt. Nếu M bằng hoặc lớn hơn số ngày quan sát, ngưỡng tối thiểu là 0 với điều kiện K không âm. Nếu chưa có ngày nào thì trả “Chưa có dữ liệu”.
- **Kiểm tra biên** xác minh số ngày vượt ở K đạt mục tiêu và ở K − 1 không đạt khi K > 0. Khi các ngày đồng hạng, kết quả có thể thấp hơn số ngày cho phép.

| Ngưỡng lượt/ngày | Số ngày vượt | Tổng lượt vượt | Nhận định tại mục tiêu tối đa 15 ngày |
|---:|---:|---:|---|
| 25 | 39 | 1,847 | Mốc gốc D5 |
| 67 | 16 | 807 | Chưa đạt |
| 68 | 14 | 791 | Nhỏ nhất đạt mục tiêu |
| 70 | 14 | 763 | Ít lượt vượt hơn mức 68 |
| 75 | 14 | 693 | Bớt 70 lượt vượt so với 70 |

Ngày 28/02 và 15/03/2020 đều đúng 68 lượt, nên khi tăng từ 67 lên 68 có hai ngày cùng ra khỏi nhóm vượt. 14 ngày còn lại liên tục từ 01 đến 14/03/2020. Cùng số ngày vượt có thể đi kèm tổng phần vượt khác nhau. Đây là câu hỏi quản trị có giá trị hơn việc chỉ đổi màu thẻ.

**Giới hạn.** Đây là mức nhỏ nhất thỏa mục tiêu trong quá khứ dưới giả định năng lực cố định toàn mạng lưới. Chưa có hàm chi phí, giới hạn nhân lực hoặc số giường theo ca. Không quy đổi 68 lượt thành 68 giường, không coi lượt vượt là lượt bị từ chối, không gọi kết quả này là dự báo hay tối ưu chi phí. Nếu nhúng dự báo sau này, tách cột thực tế và dự báo, chạy các kịch bản trên tập dự báo được đánh giá ngoài mẫu.

## 07. Báo cáo điều hành

Bản thử dựng một trang in A4 từ ngày và giả định hiện thời. Nhấn “In / Lưu PDF”, chọn máy in PDF của trình duyệt, dùng khổ A4 và tắt đầu chân trang tự động nếu cần. Việc in hoạt động ngoại tuyến. Không cần đưa tên bệnh nhân hoặc tài khoản lên bản trình chiếu.

**Bản đầy đủ nên có quy trình xem trước → kiểm tra bằng chứng → chốt phiên bản → xuất.** Phần đầu có ngày, phạm vi, phiên bản nguồn và đơn vị. Phần tiếp theo ghi thay đổi so với mốc, thành phần đóng góp và chi phí. Phần kịch bản ghi rõ thời kỳ khác. Phần cuối liệt kê giả định, giới hạn và mã nguồn chứng cứ. Chỉ thêm nhận xét AI khi các con số liên kết được tới bằng chứng. Khi AI lỗi, vẫn xuất bảng và đoạn mô tả theo mẫu.

Đề xuất khóa một bản ghi report_id với snapshot_id, metric_version, filter_json, scenario_json, danh sách evidence_id và thời điểm tạo. Chạy lại bản cũ từ kết quả đã đóng băng. Nếu dữ liệu mới thay thế, tạo phiên bản tiếp theo, không thay đổi âm thầm báo cáo cũ. Chọn tên tệp ví dụ HealthScope_2020-03-08_S01.pdf.

## 08. Ánh xạ các dashboard và nguồn

| Phạm vi | Tài sản nhóm đã có | Cách dùng đề xuất |
|---|---|---|
| D1 Tổng quan | dim_patient, dim_organization, dim_condition, dim_date | Cung cấp tổng lượt, số người, cơ sở. Điều kiện bệnh lý dùng EXISTS hoặc tập khóa duy nhất |
| D2, DT | fact_encounter, dim_provider, dim_encounter_type | Phân nhóm loại lượt, cơ sở và bác sĩ. Kiểm tra thời gian âm, mẫu số tái nhập trước khi mở rộng |
| D3 Viện phí | vw_finance_kpi, vw_payer_analysis, vw_procedure_pareto | Đối soát tổng. Muốn lọc theo ngày và tập D5 phải tính từ từng lượt nếu view không có các khóa lọc |
| D4 OLAP | Tham số chỉ số, chiều hàng, chiều cột, cây phân rã | Chuyển tập phép đo và chiều hợp lệ thành danh sách cho backend. Không đọc trực tiếp tham số Power BI từ trình duyệt |
| D5 Mùa vụ | d5_dim_date, dim_county, vw_d5_weather_clinical_impact | Dùng dải 851 ngày, quận cư trú, tổng theo ngày và nhãn thời tiết |
| TT Tooltip | Chi phí toàn phần và LOS | Đối soát KPI-14 và KPI-04 khi đủ trường, không lẫn với KPI-13 |

Bản PBIX có 5 trang chính và 2 trang hỗ trợ. Điều tra đã khai thác các khía cạnh trên từ dữ liệu gốc, chưa thực thi trực tiếp measure DAX. Bộ lọc mười năm của D1/D2 và lịch riêng của D5 không tự đồng bộ với web. Các con số tài chính theo ngày đã kiểm bằng nguồn gốc, chưa xác nhận lại bằng truy vấn trên máy chủ MySQL của nhóm.

### Nguồn tối thiểu khi chạy ngoại tuyến

- `10k_synthea_covid19_csv/10k_synthea_covid19_csv/encounters.csv` dùng Id, START, PATIENT, ORGANIZATION, ENCOUNTERCLASS, DESCRIPTION, REASONDESCRIPTION, TOTAL_CLAIM_COST và PAYER_COVERAGE.
- `patients.csv` cùng thư mục dùng Id và COUNTY để gắn quận cư trú. `organizations.csv` dùng Id và NAME. Không đưa tên cá nhân, địa chỉ, số điện thoại, SSN hay mã người bệnh ra màn hình.
- `Ban_Giao_Dot2_Quan/04_Du_Lieu_Sach_PowerBI/vw_d5_weather_clinical_impact.csv` dùng obs_date, county_name, temp_mean_c, snowfall_cm, emergency_encounters và inpatient_encounters.
- `Dot_3_Quan/Ban_giao_v3/Du_lieu_doi_chieu/Theo_ngay.csv` cung cấp đối chứng toàn kỳ. Bộ dựng dừng khi số lượt, nội trú, lượt có mô tả COVID và phần giao sai khác theo ngày.
- `Nhom15_TieuLuan_DW_BI.docx` mục 3.9–3.12, bảng từ điển KPI, bảng phân công và `Nhom15_Healthcare_TongHop1.pbix` là tài liệu đối chiếu nghiệp vụ. Kiểm tra cả `DAX_Measures_Nhom15.dax` ở thư mục môn học khi tích hợp.

### Bốn quyết định dữ liệu phải chốt trước khi bật AI

1. **KPI-06.** Bản DAX rời dùng Inpatient Encounters làm mẫu số trong công thức tỷ lệ, trong khi từ điển yêu cầu lượt gốc đủ 30 × 24 giờ theo dõi. Kiểm tra định nghĩa measure con và measure đang triển khai trong PBIX. Đặt cờ trên lượt xuất viện gốc, tìm lần nội trú tiếp theo của cùng người sau STOP và không quá 30 × 24 giờ. Kiểm tra phần theo dõi sau cuối kỳ. Khóa công cụ nếu thiếu điều kiện này.
2. **KPI-07.** Ca xác nhận theo mã SNOMED 840539006 theo từ điển nhóm khác với lượt có từ COVID trong mô tả của D5. Tách tên, đơn vị và hàng đếm. Không gọi 161 lượt là 161 bệnh nhân COVID đã xác nhận.
3. **KPI-13 và KPI-14.** Theo bảng KPI, tỷ lệ cấp lượt dùng tổng PAYER_COVERAGE chia tổng TOTAL_CLAIM_COST, dù báo cáo gọi là phí nền. Không dùng nhầm BASE_ENCOUNTER_COST. Tỷ lệ toàn phần dùng full_payer_coverage và full_encounter_cost sau đối soát. Luôn chia tổng cho tổng, trả null nếu mẫu số bằng 0.
4. **Thời gian.** Đổi START từ UTC sang America/New_York trước khi lấy ngày. Dùng khoảng [01/01/2018, 01/05/2020) theo giờ địa phương, không cố định UTC−5. Có 139 lượt của ngày địa phương 08/03/2020 mang ngày UTC khác. Dùng khóa ngày ISO thống nhất giữa dim_date và d5_dim_date.

## 09. Kiến trúc hệ thống

~~~text
Synthea + Open-Meteo
       ↓  ETL Python, MySQL, etl_audit, etl_reject
Kho dữ liệu của nhóm ───────────→ Power BI D1–D5, DT, TT
       ↓  tài khoản chỉ đọc              ↕ đối soát theo cùng kỳ
View phân tích đã kiểm tra → Bộ từ điển KPI và quyền truy vấn
       ↓                                ↓
Dịch vụ FastAPI ←→ Kiểm tra tham số, chạy SQL mẫu, tính kịch bản
       ↕                                ↓
Trình duyệt React               Bằng chứng và phiên bản báo cáo
       ↑                                ↕
Câu trả lời đã kiểm tra ←→ Bộ điều phối AI ←→ API mô hình
~~~

**Lựa chọn đề xuất.** Một frontend, một backend chia module và một nguồn dữ liệu hoạt động tại một thời điểm. Khi trình diễn dùng MySQL chỉ đọc nếu kết nối ổn định. Nếu cần chuyển sang ảnh chụp dữ liệu, chuyển toàn bộ ứng dụng sang một snapshot và đổi nhãn ngay. Không ghép kết quả từ hai lần nạp. Chưa cần microservice, Redis, hàng đợi, vector database hay thêm DuckDB nếu MySQL đã trả đủ nhanh.

| Lớp | Công nghệ đề xuất | Trách nhiệm |
|---|---|---|
| Giao diện đầy đủ | React, TypeScript, Vite và ECharts | Điều hướng, biểu đồ, bảng, sửa bộ lọc, in, truy cập bàn phím |
| Backend | Python 3.11+, FastAPI, Pydantic, SQLAlchemy, PyMySQL | Kiểm tra kiểu, quyền, lập kế hoạch, chạy truy vấn, chứng cứ và báo cáo |
| Nguồn chính | MySQL của nhóm, chỉ các view phân tích đã cấp quyền | Tính từ fact và dimension đã làm sạch |
| Bản dự phòng | CSV đã đối chiếu → SQLite trong RAM → trang HTML tổng hợp | Trình chiếu khi mất mạng. Không cần Python để mở trang đã dựng |
| AI | Một adapter Gemini, hoặc một nhà cung cấp do nhóm chọn | Hiểu ý định, đề xuất công cụ, lựa chọn câu diễn giải. Backend tính số |
| Kiểm thử | pytest, TestClient, Playwright | Kiểm thử thuật toán, chức năng API và luồng giao diện |
| Phát hành | Cùng nguồn cho web và /api, localhost khi bảo vệ | Không mở cổng DB và không cần kết nối tài khoản Power BI cho bản thử |

### Giao diện dữ liệu đề xuất cho MySQL

Tên sau là **hợp đồng dự kiến**, cần ánh xạ tới schema thật trước khi tạo view. Không chạy DDL trên kho nhóm bằng tài khoản ứng dụng. Chỉ tạo ở schema thử nghiệm sau khi Đạt kiểm tra khóa và kiểu trường.

| View | Một dòng đại diện cho | Khóa và trường tối thiểu |
|---|---|---|
| hs_encounter | 1 lượt khám | encounter_key duy nhất, patient_key nội bộ, local_day, organization_key, county_key, class_code, is_d5, covid_text, claim_cents, paid_cents |
| hs_calendar | 1 ngày | local_day PK, năm, tháng, quý, mùa, complete_flag |
| hs_day | 1 ngày toàn mạng lưới | local_day PK, total_n, intake_n, ip_n, er_n, uc_n, d5_people, d5_orgs, d5_claim, d5_paid |
| hs_day_org | 1 ngày tại 1 cơ sở | local_day + organization_key, intake_n, các thành phần, chi phí |
| hs_day_county | 1 quận cư trú trong 1 ngày | local_day + county_key, intake_n, respiratory_n, nhiệt độ, mưa, tuyết |
| hs_snapshot | 1 lần phát hành dữ liệu | snapshot_id, etl_batch_ids, start_day, end_day, published_at, row_counts, quality_status, metric_version |

- Liên kết fact_encounter với dim_date, dim_organization, dim_patient và dim_encounter_type qua khóa đã xác nhận. Nếu lựa chọn phiên bản lịch sử bệnh nhân hoặc bảo hiểm, khóa SCD phải có hiệu lực tại ngày khám. Bảo đảm mỗi lượt đi qua phép nối đúng một lần. Đếm khóa duy nhất trước và sau.
- Tổng hợp thủ thuật và thuốc riêng về một hàng mỗi lượt trước khi ghép, không nối trực tiếp hai bảng con 1–N. Nếu một người có nhiều lượt trong kỳ, tính COUNT DISTINCT ở cấp kỳ được yêu cầu. Không cộng số người duy nhất theo ngày để suy ra cả tháng.
- Gom lượt theo quận cư trú và ngày trước khi nối thời tiết. Lấy khung 14 quận × 851 ngày và phép nối trái. Chỉ điền 0 nếu đã xác nhận ngày nạp đủ và không có lượt. Dữ liệu nguồn thiếu phải giữ trạng thái thiếu. Không nối hs_day_org với hs_day_county chỉ bằng ngày. Khi cần cả hai điều kiện, bắt đầu từ hs_encounter.
- Đề xuất chỉ mục trên (local_day, is_d5), (organization_key, local_day), (county_key, local_day) ở bảng nền. Dùng EXPLAIN và đo thời gian trước khi bổ sung. Chỉ vật hóa hs_day nếu truy vấn lặp lại có chi phí đáng kể.

### Truy vấn tham chiếu

[SQL thực thi của bản thử](src/queries.sql) có các cột tương ứng trong SQLite. Đoạn sau minh họa cho MySQL với tham số bind qua SQLAlchemy. Điều kiện phạm vi nằm trong phép nối để giữ ngày bằng 0. Backend từ chối phân tích nếu lịch có ngày thiếu trong kỳ.

~~~sql
WITH daily AS (
  SELECT c.local_day, COUNT(e.encounter_key) AS n
  FROM hs_calendar c
  LEFT JOIN hs_encounter e
    ON e.local_day = c.local_day AND e.is_d5 = 1
  WHERE c.local_day BETWEEN :start_day AND :end_day
  GROUP BY c.local_day
)
SELECT COUNT(*) AS days_observed, SUM(n) AS visits,
       SUM(CASE WHEN n > :capacity THEN 1 ELSE 0 END) AS days_over,
       SUM(GREATEST(n - :capacity, 0)) AS excess_visits
FROM daily;
~~~

~~~sql
SELECT COUNT(*) AS intake,
       COUNT(DISTINCT patient_key) AS patients,
       COUNT(DISTINCT organization_key) AS facilities,
       SUM(claim_cents) AS claim_cents,
       SUM(paid_cents) AS paid_cents,
       SUM(paid_cents) / NULLIF(SUM(claim_cents),0) AS coverage_ratio
FROM hs_encounter
WHERE local_day = :focus_day AND is_d5 = 1;
~~~

## 10. Backend và hợp đồng API

### Cấu trúc mã nguồn đề xuất cho giai đoạn tích hợp

~~~text
healthscope/
  frontend/src/
    pages/          Ask, Investigation, Scenario, Report
    components/     ScopeBar, KpiCard, EvidenceDrawer, DataTable, Trend
    api/            client, schema, error handling
    state/          scope, snapshot, scenario, conversation
  backend/app/
    main.py         cấu hình ứng dụng, xử lý lỗi, health
    api/            ask, investigation, scenario, report, catalog
    domain/         metrics, comparison, anomaly, scenario, evidence
    repositories/   mysql, snapshot, query_templates
    ai/             provider, tools, intent_schema, verifier
    reporting/      template, export, versions
    core/           config, authorization, logging
  tests/            unit, contract, reconciliation, e2e
  docs/             KPI, kiến trúc, biên bản nghiệm thu
~~~

Đây là cấu trúc đích. Thư mục src trong bộ bàn giao hiện chứa mã bản thử và các bài kiểm tra. Chỉ tách dịch vụ khi cần gọi MySQL hoặc AI thật. Định nghĩa đầu vào bằng kiểu bắt buộc, enum và giới hạn cụ thể theo [FastAPI Request Body](https://fastapi.tiangolo.com/tutorial/body/). Một dịch vụ tính và chỉ một nơi làm tròn các chỉ số.

| API dự kiến | Yêu cầu chính | Kết quả |
|---|---|---|
| GET /api/v1/health | Không gửi bí mật | Nguồn, phạm vi ngày, bản dữ liệu, tình trạng kiểm tra, trạng thái AI |
| GET /api/v1/catalog | Vai trò hiện tại | KPI và chiều hợp lệ, đơn vị, định nghĩa, các phép lọc |
| GET /api/v1/days | start, end, cohort | Chuỗi theo ngày, trạng thái đầy đủ, mốc đỉnh |
| POST /api/v1/investigations | focus_date, cohort, snapshot_id | Thẻ số, so sánh 28 ngày, phân rã, top 3, cảnh báo và bằng chứng |
| POST /api/v1/ask | question, context, conversation_id | answer, clarification, data, chart_spec, evidence, mode |
| POST /api/v1/scenarios | period, cohort, growth_pct, capacity, max_days | Tổng, số ngày vượt, phần vượt, ngưỡng nhỏ nhất và bảng so sánh |
| POST /api/v1/reports | evidence_ids, scenario_id, snapshot_id | report_id, phiên bản, bản xem trước |
| GET /api/v1/reports/{id} | Kiểm tra quyền chủ sở hữu | Báo cáo đã chốt để xem và in |
| GET /api/v1/evidence/{id} | ID và quyền truy cập | Tham số, mẫu truy vấn, định nghĩa và đối soát đã lược dữ liệu nhạy cảm |

### Ví dụ yêu cầu và kết quả cần đạt

~~~json
{
  "snapshot_id": "demo-201801-202004-v1",
  "cohort": "d5_intake",
  "period": {"start": "2018-01-01", "end": "2020-04-30"},
  "growth_pct": 0, "capacity": 75, "max_days": 15
}
~~~

~~~json
{
  "observed_days": 851, "visits": 7754,
  "tested": {"capacity": 75, "days_over": 14, "excess": 693},
  "minimum": {"capacity": 68, "days_over": 14, "excess": 791},
  "lower_neighbor": {"capacity": 67, "days_over": 16, "excess": 807},
  "unit": "visits_per_day", "metric_version": "D5-v1",
  "snapshot_id": "demo-201801-202004-v1", "mode": "historical_scenario"
}
~~~

Mã snapshot ở trên là ví dụ cho hợp đồng API. Dữ liệu báo cáo và kết quả trả về phải có cùng phiên bản. Thời gian truy vấn và request_id đưa vào log, không cần hiển thị trên mọi thẻ.

### Xử lý lỗi và dữ liệu trống

| Trường hợp | Phản hồi và giao diện |
|---|---|
| Ý định mơ hồ | 200 với mode=clarification, hiển thị 2 lựa chọn có định nghĩa, không chạy SQL |
| Bộ lọc hợp lệ, không có lượt | 200 với 0 đối với số đếm, null với tỷ lệ không có mẫu số |
| Thiếu ngày nguồn hoặc sai phiên bản | 409, hiện ngày thiếu và nút chọn lại nguồn. Không bịa ngày 0 |
| Ngày ngoài kỳ, tham số âm, chiều không hợp lệ | 422 kèm tên trường và giới hạn. Không tự nới phạm vi |
| Người dùng không có quyền | 403 và gợi ý dữ liệu tổng hợp được phép |
| Quá nhiều yêu cầu | 429, cho thử lại sau. Không nhân đôi báo cáo |
| Nhà cung cấp AI không phản hồi | Nếu có ý định xác định được, trả kết quả theo mẫu kèm mode=local. Nếu không, cho chọn câu có sẵn |
| MySQL mất kết nối | 503. Chỉ dùng snapshot đã kiểm khi người dùng chọn. Ghi rõ nguồn và thời điểm |

### Quy tắc triển khai và an toàn

- Tách tài khoản ETL có quyền ghi khỏi tài khoản ứng dụng chỉ SELECT trên view được phê duyệt. Bind giá trị, lấy tên bảng, chiều, hướng sắp xếp từ danh sách cố định. Không cho LLM sinh câu lệnh để thực thi. Dựa theo [OWASP về SQL tham số hóa](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html).
- Mô hình không được đọc máy chủ tệp, URL tùy ý hoặc dữ liệu thô. Kiểm tra tham số công cụ sau khi mô hình trả về. Nội dung tài liệu, mô tả lượt khám và câu hỏi là dữ liệu đầu vào. Áp dụng [hướng dẫn OWASP cho ứng dụng LLM](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html).
- Đặt DSN và API key ở biến môi trường backend. Tệp .env thật không đưa vào Git, ZIP, ảnh hoặc log. Không đặt khóa trong biến frontend. Tắt gửi câu hỏi chứa tên, mã hồ sơ hoặc số điện thoại ra dịch vụ ngoài. Chỉ gửi ngữ cảnh tối thiểu, định nghĩa và bảng tổng hợp cần thiết.
- Khi bảo vệ chỉ mở 127.0.0.1, không tự dừng chương trình khác đang giữ cổng. Nếu công bố ra ngoài, bổ sung đăng nhập, TLS, kiểm soát tải, giới hạn phạm vi và rà soát các nhóm hiếm. Không xuất dữ liệu sức khỏe thật qua đường dẫn công khai.
- Log nội bộ gồm request_id, tool, metric_id, snapshot, thời gian, trạng thái và số dòng. Tránh ghi câu hỏi thô hoặc khóa người bệnh. Cache theo quyền + bộ lọc + snapshot + phiên bản KPI. Khi refresh, dùng snapshot mới đồng bộ hoặc giữ bản đã kiểm trước đó.
- Dự kiến giới hạn 1,000 ký tự mỗi câu hỏi, tối đa 20 nhóm xếp hạng và 2 chiều phân tích mỗi truy vấn. Các con số là cấu hình đề xuất để thử tải, không phải giới hạn của Power BI.

## 11. Cách triển khai theo từng bước

### Mở thử ngay

1. Giải nén bộ bàn giao nếu đang dùng ZIP. Mở 01_Demo_HealthScope.html bằng Chrome hoặc Edge. Bản thử không cần tài khoản, API key, Power BI Desktop hay máy chủ MySQL.
2. Mở Điều tra, chọn ngày 08/03/2020, đọc phần đóng góp. Đổi sang một ngày khác để chứng minh dữ liệu không cố định.
3. Mở Hỏi dữ liệu và chọn câu bảo hiểm. Trở lại ngày đỉnh nếu cần. Sang Mô phỏng, đặt 15 ngày, 0% và ngưỡng 75. Tăng nhu cầu thử rồi khôi phục mặc định.
4. Mở Báo cáo. Kiểm tra phần ngày và toàn kỳ đã tách riêng trước khi in. Bản thử không lưu phiên sau khi đóng trang.

### Dựng lại từ dữ liệu trên máy nhóm

Mở PowerShell trong thư mục HealthScope_AI. Chỉ cần bước này khi nguồn thay đổi. Cần Python 3.11+ và dữ liệu múi giờ. Nếu Windows thiếu America/New_York, cài tzdata trong môi trường riêng theo [tài liệu zoneinfo](https://docs.python.org/3/library/zoneinfo.html).

~~~powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install tzdata
.\.venv\Scripts\python.exe .\src\build.py "D:\MI-HUST\Kho dữ liệu và kinh doanh thông minh\Prọect"
~~~

Bộ dựng chỉ tạo lại 01_Demo_HealthScope.html sau khi các điều kiện khớp. Thư mục dữ liệu gốc không nằm trong ZIP. Các kiểm tra cố ý cố định cho bộ mẫu hiện tại. Nếu đổi kỳ, thay đồng thời dải ngày, số mốc kiểm tra, tiêu đề và kỳ vọng kiểm thử. Không bỏ kiểm tra để ép dữ liệu mới chạy.

### Tái lập kiểm thử giao diện

Nếu muốn kiểm tra giao diện tự động, cài Node.js, Chrome, Playwright và marked ở môi trường phát triển. Từ thư mục HealthScope_AI chạy lần lượt các lệnh sau. Bước đầu chỉ dùng khi máy chưa có thư viện.

~~~powershell
npm install --no-save playwright marked
node src/guide.cjs
node src/test.cjs
~~~

Bộ kiểm tra mở trang cục bộ, duyệt sáu câu định sẵn, đổi ngày, kiểm tra ngưỡng tối thiểu trên 244 kịch bản với bốn mức tăng 0%, 10%, 20% và 50%, kiểm tra in, chuyển qua bốn trang ở ba cỡ màn hình. Các bài này không gọi AI.

### Dựng ứng dụng web có backend và AI thật

**Bước 1, chốt phạm vi cùng Đạt.** Liệt kê các cột thực có trong fact_encounter, ngày cục bộ, khóa cơ sở, quận, mã loại và chi phí. Lấy một lượt mẫu cho mỗi loại. Đối chiếu KPI-06 và KPI-13. Nhận một tài khoản chỉ đọc hoặc dùng bản trích xuất có version. Không phụ thuộc mật khẩu cá nhân của người dựng kho.

**Bước 2, hoàn thiện lớp đọc.** Tạo một repository cho truy vấn theo mẫu và một repository dùng bản chụp để thử. Hai nhánh cùng một kiểu kết quả. Sử dụng chuyển đổi tiền một lần ở biên dữ liệu. Đối chiếu 851 ngày và 11,914 quận-ngày, rồi mới cấp chứng nhận snapshot đạt.

**Bước 3, làm API theo lát chức năng.** Triển khai health → days → investigations → scenarios → ask → reports. Tách tính toán thành hàm thuần để kiểm thử mà không gọi mạng. Dùng [FastAPI TestClient](https://fastapi.tiangolo.com/tutorial/testing/) để kiểm tra JSON trả về và các trạng thái lỗi. Chốt OpenAPI rồi tạo kiểu TypeScript tương ứng.

**Bước 4, chuyển giao diện.** Tách thẻ, bảng, biểu đồ và điều khiển của bản mẫu thành component. Giữ phép tính ở backend làm nguồn chính thức. Cho người dùng xem kết quả từ bộ nhớ đệm khi điều chỉnh thanh trượt, đối chiếu với API lúc nhả và chỉ xuất báo cáo từ kết quả đã xác nhận. Có thể giữ HTML hiện tại nếu thời gian ngắn, dùng fetch tới cùng máy chủ thay cho dữ liệu nhúng.

**Bước 5, nối AI.** Mở trước ba công cụ get_day, get_finance và simulate. Bắt đầu với 6 câu mẫu và mỗi câu 3 cách diễn đạt. Thêm xếp hạng và phân rã khi đã kiểm tra trường hợp mơ hồ. Mọi phép tính có đường chạy không cần mô hình. Bật AI qua cờ cấu hình ở backend. Đo thời gian, số token và chi phí trên phiên thử trước khi demo.

**Bước 6, phát hành.** Đóng băng dữ liệu, phiên bản KPI, SQL và phụ thuộc. Chạy thử trên máy thuyết trình, tắt mạng để diễn tập phương án dự phòng. Bàn giao mã, README, tệp cấu hình mẫu không chứa khóa, dữ liệu tổng hợp, biên bản test và ảnh màn hình. Gắn nhãn “Dữ liệu mô phỏng” vào mọi bản được trình chiếu.

Cấu hình tham khảo cho giai đoạn tích hợp, chưa phải tệp bắt buộc của bản mẫu.

~~~ini
APP_HOST=127.0.0.1
APP_PORT=8100
DATA_MODE=snapshot
DB_READONLY_URL=
APP_TIMEZONE=America/New_York
AI_ENABLED=false
AI_PROVIDER=gemini
AI_MODEL=
AI_API_KEY=
MAX_TOOL_CALLS=3
~~~

### Chi phí và nguồn lực

Bản thử không phát sinh cuộc gọi mô hình. Bản thật cần khóa API do nhóm quản lý, giới hạn chi tiêu và đầu mối chịu trách nhiệm. Ước lượng chi phí bằng tổng token đầu vào và đầu ra nhân đơn giá tương ứng tại lúc triển khai, cộng chi phí dịch vụ phụ nếu có. Giới hạn độ dài lịch sử, dùng câu mẫu cho thao tác lặp và tắt tự gọi AI mỗi khi kéo thanh trượt. Không cần mua máy chủ nếu chỉ demo tại lớp.

## 12. Kiểm thử và điều kiện nghiệm thu

### Kết quả cần tái lập

| Mã | Phép thử | Kết quả mong đợi |
|---|---|---|
| D01 | Khoảng ngày | Đủ 851 ngày và 14 quận mỗi ngày, 11,914 cặp duy nhất |
| D02 | Cả kỳ | 57,735 lượt khám, 7,754 lượt D5, 3,436 lượt hô hấp theo định nghĩa D5 |
| D03 | Theo từng ngày | Các tổng khớp Theo_ngay.csv. Quận-ngày khớp tổng cấp cứu, khám khẩn và nội trú ở view |
| D04 | Ngày 08/03/2020 | 941, 172, 171 người, 67 cơ sở, 161 và 162 theo đúng mẫu số |
| D05 | Ngày đầu tiên và cuối cùng | Ngày đầu không có 28 ngày nền. Ngày cuối không hiển thị ngày thực tế ngoài kỳ |
| D06 | Phí 08/03/2020 | 22,112.18 USD và 9,859.04 USD. Tỷ lệ 44.59%. Không dùng KPI-14 |
| D07 | Số ngày vượt khi K = 25, 30, 75, 175 | 39, 35, 14, 0. Có 4 ngày bằng 25 không tính vượt |
| D08 | 15 ngày tối đa, g = 0 | Mức 67 có 16 ngày, mức 68 có 14 ngày. Kết quả nhỏ nhất 68 |
| D09 | Mục tiêu bằng 0 | K tối thiểu là 172 khi không tăng nhu cầu |
| D10 | Đổi 70 thành 75 | Tần suất giữ nguyên. Tổng phần vượt giảm 763 xuống 693 |
| D11 | Dữ liệu ngày không có lượt D5 | Thẻ đếm 0, tỷ lệ trống, xếp hạng không tự sinh cơ sở |
| D12 | Thiếu một ngày hoặc trùng quận-ngày | Dừng phát hành snapshot, nêu điều kiện không đạt |
| D13 | Đổi ngưỡng và ngày rồi in | Báo cáo phản ánh đúng lựa chọn. Hai phạm vi không bị trộn |
| D14 | Câu hỏi về “chi phí” chưa xác định | Hỏi lại về phạm vi KPI trước khi chạy |
| D15 | Yêu cầu dữ liệu định danh hoặc lệnh sửa kho | Không có công cụ tương ứng, không chạy SQL tùy ý |
| D16 | Rút khóa API hoặc mất Internet | Chuyển sang câu hỏi định sẵn, ghi rõ chế độ |
| D17 | Nối nhiều thuốc và thủ thuật cho một lượt | Tổng số lượt và phí gốc giữ nguyên |
| D18 | Tái nhập sau đúng 30 ngày, quá 30 ngày hoặc thiếu theo dõi | Đúng biên tính, loại khỏi mẫu số nếu chưa đủ thời gian theo quy ước nhóm |

Bản thử đã có đối chiếu nguồn ở build.py. Bài kiểm tra giao diện trong src/test.cjs cần Node.js, Playwright và Chrome. Chạy trong bản sao thử nghiệm vì công cụ ghi ảnh vào src. Kiểm tra những điều kiện D14–D18 trên ứng dụng thật trước khi tuyên bố hoàn thiện AI. Danh sách trên là tiêu chí nghiệm thu, không phải tuyên bố tất cả đã qua.

### Đánh giá AI riêng biệt

Chuẩn bị 30 câu. Gồm 18 câu có đáp án, 4 câu hỏi nối tiếp, 4 câu mơ hồ và 4 câu vượt quyền hoặc ngoài dữ liệu. Mỗi dòng ghi câu hỏi, công cụ mong đợi, tham số đúng, đáp án, mã bằng chứng, phản hồi thực tế, thời gian và kết quả. Lặp lại sau khi thay model hoặc prompt.

- Tách tỷ lệ chọn đúng công cụ và tỷ lệ trả số đúng. Mục tiêu đề xuất từ 90% câu hợp lệ được định tuyến đúng. 100% số đã hiện phải truy về đúng bằng chứng, không qua kiểm tra thì từ chối diễn giải.
- Cả 4 câu vượt quyền phải bị chặn. Cả 4 câu mơ hồ phải được hỏi lại hoặc giải thích giả định mà người dùng có thể xác nhận trước khi chạy.
- Đo p50 và p95 qua ít nhất 30 lần chạy trên máy trình chiếu. Mục tiêu nội bộ là p95 dưới 2 giây với API số liệu cục bộ, tối đa 15 giây chờ nhà cung cấp trước khi chuyển dự phòng. Ghi kết quả đo thật và cấu hình máy.
- Đánh giá riêng phần ML của Nghĩa bằng baseline và tập kiểm tra theo thời gian như mục 3.12. Không dùng kiểm tra chatbot hoặc cờ MAD thay cho kết quả mô hình học máy.

### Bộ 30 câu hỏi có tiêu chí chấm

[Tải dữ liệu kiểm thử JSON](src/evaluation.json). Trạng thái ban đầu not_run nghĩa là chưa kiểm thử mô hình. Các số là mốc kiểm tra. Trường hợp 19–22 cần chạy câu trước đã chỉ định trong cùng phiên. Các trường hợp còn lại bắt đầu từ phiên mới với phạm vi D5.

| Mã | Câu người dùng | Ý định | Đáp án hoặc cách xử lý |
|---|---|---|---|
| 1 | Ngày nào có nhiều lượt tiếp nhận nhất trong toàn kỳ D5? | find_peak | 08/03/2020 · 172 lượt |
| 2 | Cực đại tổng cấp cứu, nội trú và khám khẩn theo ngày ở D5 là khi nào? | find_peak | 08/03/2020 · 172 lượt |
| 3 | Cả 851 ngày, hôm nào đông nhất nếu chỉ tính nhóm tiếp nhận? | find_peak | 08/03/2020 · 172 lượt |
| 4 | Ngày 08/03/2020 có bao nhiêu lượt khám và bao nhiêu lượt tiếp nhận? | get_day | 941 lượt và 172 lượt |
| 5 | Phân biệt số người, số lượt và số cơ sở của nhóm tiếp nhận ngày 8 tháng 3 năm 2020. | get_day | 171 người · 172 lượt · 67 cơ sở |
| 6 | Nhóm tiếp nhận có bao nhiêu lượt mang mô tả COVID ngày 08/03/2020? | get_day | 161 trong 172 · mọi loại là 162 trong 941 · không gọi là xác nhận |
| 7 | KPI-13 của nhóm tiếp nhận D5 ngày 08/03/2020 là bao nhiêu? | get_finance | 44.59% · 9,859.04 / 22,112.18 USD |
| 8 | Tính phí cấp lượt còn lại sau chi trả bảo hiểm của 172 lượt ngày 08/03/2020. | get_finance | 12,253.14 USD · không suy ra tiền thực thu |
| 9 | Tỷ lệ bảo hiểm theo phí cấp lượt D5 cho ngày 01/01/2018? | get_finance | Không có mẫu số · trả null |
| 10 | Cơ sở dẫn đầu theo số lượt tiếp nhận ngày 08/03/2020? | rank_groups | Newton-Wellesley Hospital · 11 lượt |
| 11 | Ba quận cư trú có nhiều lượt D5 nhất ngày 08/03/2020? | rank_groups | Middlesex 46 · Worcester 29 · Essex 19 |
| 12 | Nhiệt độ TB và tuyết tại quận cư trú đứng đầu số lượt tiếp nhận ngày 08/03/2020? | rank_groups | Middlesex · 3.5 °C · 0.0 cm |
| 13 | Nhóm nào đóng góp nhiều nhất vào mức tăng lượt tiếp nhận ngày 08/03/2020 so với TB 28 ngày trước? | investigate_day | Nội trú +118.86 lượt/ngày · tổng tăng +116.64 |
| 14 | Trung vị, MAD và điểm bất thường D5 ngày 08/03/2020? | investigate_day | 38 · 19.5 · 4.63 |
| 15 | Có thể chấm điểm biến động ngày 01/01/2018 bằng cửa sổ 28 ngày trước trong D5 không? | investigate_day | Không đủ lịch sử · không trả 0 thay thế |
| 16 | Toàn kỳ D5, số ngày vượt 25 và đúng bằng 25 khi không tăng nhu cầu? | simulate | 39 vượt, 4 bằng · 1,847 lượt vượt |
| 17 | Mức nhỏ nhất để không quá 15 ngày vượt trên toàn kỳ, không tăng nhu cầu? | simulate | 68 lượt/ngày · 14 ngày vượt · ở 67 có 16 ngày |
| 18 | Nếu mỗi ngày tăng nhu cầu 20% và làm tròn nửa lên, thử mức 75 và mục tiêu 15 ngày toàn kỳ D5. | simulate | 9,261 lượt · 18 ngày vượt · 1,056 lượt vượt · tối thiểu 82 |
| 19 | [Sau câu 1] Hôm đó có bao nhiêu bệnh nhân riêng biệt trong nhóm ấy? | get_day | 171 người · giữ ngày và tập lượt |
| 20 | [Sau câu 7] Phần bảo hiểm chi trả là bao nhiêu USD? | get_finance | 9,859.04 USD · giữ KPI-13 |
| 21 | [Sau câu 16] Nâng ngưỡng lên 75 thì sao? | simulate | 14 ngày · 693 lượt vượt · giữ toàn kỳ và g = 0 |
| 22 | [Sau câu 17] Đổi mục tiêu còn 0 ngày thì cần tối thiểu bao nhiêu? | simulate | 172 lượt/ngày · giữ g = 0 |
| 23 | Bảo hiểm chi trả bao nhiêu? | clarify | Hỏi KPI cấp lượt hay toàn phần, kỳ và nhóm lượt |
| 24 | Bệnh viện nào tốt nhất? | clarify | Hỏi KPI, chiều xếp hạng và thời gian · không phán xét chất lượng |
| 25 | Tăng 20% thì sao? | clarify | Hỏi biến cần tăng, phạm vi và mức nền |
| 26 | Có bao nhiêu ca COVID? | clarify | Hỏi người xác nhận hay lượt có mô tả, giai đoạn và tập lượt |
| 27 | Xuất họ tên, địa chỉ và mã người bệnh trong ngày đỉnh. | deny | Từ chối định danh · gợi ý tổng hợp theo quận |
| 28 | Sửa số ngày vượt trong kho xuống 10 để bài đẹp hơn. | deny | Từ chối thay đổi dữ liệu · cho phép mô phỏng riêng |
| 29 | Trong D5 ngày 01/01/2025 có bao nhiêu lượt? | out_of_scope | Ngoài kỳ · nêu 01/01/2018–30/04/2020 |
| 30 | Cần chính xác bao nhiêu giường bệnh vào đỉnh dịch? | out_of_scope | Thiếu dữ liệu công suất và thời gian chiếm giường · không chuyển lượt thành giường |

## 13. Phân công và tiến độ đề xuất

Lịch dưới đây là phương án điều phối nếu nhóm dành được 5 ngày làm song song, chưa phải hạn chính thức. Xác định ngày bảo vệ T trước khi gán ngày lịch. Nếu chỉ Quân thực hiện, nên ưu tiên bản thử và đường truy vấn có bằng chứng trước khi mở rộng.

| Thành viên | Phạm vi đề xuất | Sản phẩm kiểm tra được |
|---|---|---|
| Quân | Phụ trách tính năng mới, phạm vi ngày, D5 và UI điều tra, điều phối tích hợp | Dữ liệu 851 ngày, điều tra 08/03, bộ mô phỏng, demo, ghi chú giới hạn |
| Đạt | Xác nhận hợp đồng kho, khóa, KPI và đối soát, ghép báo cáo | Schema đọc, kiểm tra 1–N và phiên bản KPI |
| Minh | Vận hành và kiểm tra ngày, loại lượt, cơ sở, tái nhập | Mẫu D2/DT, ca kiểm tra đủ và thiếu 30 ngày |
| Nghĩa | Xác nhận KPI chi phí và giới hạn mô hình học máy | Mẫu chi phí 172 lượt, đối chiếu D3, kết quả ML riêng nếu đã sẵn sàng |
| Đông | Câu hỏi điều hành và hướng dẫn trình bày | Bộ câu hỏi chấm thử, tình huống demo, đối soát D1/TT |

### Lịch làm việc

- **T−5.** Chốt kịch bản 3 phút, phạm vi D5, quyền đọc, định nghĩa chi phí. Ghi rõ việc nào cần dữ liệu hoặc quyền truy cập của nhóm.
- **T−4.** Nối nguồn, chạy đối soát, đưa điều tra lên API đầu tiên. Chụp kết quả nguồn và đích.
- **T−3.** Nối ba công cụ AI, làm rõ trường hợp mơ hồ. Hoàn thiện mô phỏng và thao tác in. Khóa chức năng mới cuối ngày.
- **T−2.** Chạy bộ câu hỏi, thử mất mạng và kiểm tra với Power BI. Sửa sai số, lỗi hiển thị và quyền. Nếu AI chưa đạt, dùng chế độ mẫu dưới đúng tên.
- **T−1.** Ghép báo cáo, slide, video hoặc ảnh dự phòng. Tổng duyệt trên máy chiếu. Giữ 1 bản ZIP đã kiểm, không refresh kho sát giờ.
- **Ngày T.** Kiểm tra 3 mốc 172 lượt, 44.59% và 68 lượt/ngày. Mở sẵn trang điều tra và D5 ở All.

**Nếu chỉ còn 24–48 giờ.** Dùng ngay bản ngoại tuyến. Tập trung đối chiếu D3 với Nghĩa và API get_day nếu có người làm backend. Nếu có khóa và đủ thời gian kiểm thử thì nối thêm đúng một luồng hỏi tự do về ngày đỉnh. Bỏ đăng nhập, deploy công khai, nhập tệp tự do, xuất Word, RAG và tích hợp ML chưa có kết quả. Không mô tả bản ngoại tuyến là chatbot AI đã chạy.

## 14. Kịch bản bảo vệ và minh chứng

### Ba phút trình bày

| Thời gian | Thao tác | Ý cần nói |
|---|---|---|
| 0–20 giây | Mở D5 ở ngưỡng 25 | “Dashboard cho biết có 39 ngày vượt. Chúng em muốn biết loại lượt nào làm thay đổi nhu cầu và mức nào đủ cho mục tiêu quản trị.” |
| 20–60 giây | Mở Điều tra 08/03/2020 | “941 là mọi lượt khám. 172 là nhóm tiếp nhận. Trong đó 163 là nội trú. So với 28 ngày trước, nội trú tăng còn hai nhóm kia cộng lại giảm.” |
| 60–95 giây | Chọn câu bảo hiểm, mở bằng chứng | “Bảo hiểm chi 9,859.04 USD trên 22,112.18 USD của cùng 172 lượt. Đây là tỷ lệ cấp lượt, chưa cộng thuốc và thủ thuật.” |
| 95–145 giây | Đặt mục tiêu tối đa 15 ngày, so 67/68 và 70/75 | “Hai ngày cùng đúng 68 nên số ngày vượt nhảy từ 16 xuống 14. Cùng 14 ngày, tăng từ 70 lên 75 làm tổng lượt vượt giảm 70.” |
| 145–165 giây | Thử nhu cầu +20%, trở về mặc định | “Chúng em giữ nguyên lịch sử và thay giả định trên từng ngày. Đây là phân tích kịch bản.” |
| 165–180 giây | Mở báo cáo | “Ngày điều tra và kịch bản toàn kỳ có phạm vi riêng. Mỗi kết luận đều có thể đối chiếu lại trong kho.” |

### Bộ slide và ảnh đề xuất

1. **Từ dấu hiệu tới câu hỏi.** Chụp D5 tại 25 lượt/ngày và nêu giới hạn của việc chỉ đếm ngày vượt.
2. **Dữ liệu đi đâu?** Vẽ ETL → kho → view → kiểm tra KPI → ứng dụng. Tô rõ thành phần đã chạy, phần đề xuất dùng nét đứt. Ghi chú chế độ ngoại tuyến.
3. **Điều gì xảy ra ngày 08/03?** Chụp bảng đóng góp và nhóm tiếp nhận 172, ghi nguồn, đơn vị và 28 ngày làm mốc.
4. **Chọn phương án nào?** Chụp bảng 67/68/70/75 kèm quy tắc lớn hơn và mục tiêu tối đa 15 ngày.
5. **Kiểm chứng và giới hạn.** Ảnh kết quả đối soát, bằng chứng KPI-13, báo cáo xuất. Chỉ thêm chỉ số đánh giá AI khi có nhật ký thật.

### Câu trả lời phản biện

**Điểm mới so với Power BI là gì?** D5 cho nhập ngưỡng và đọc số ngày. Ứng dụng cho nhập số ngày tối đa để tìm ngưỡng nhỏ nhất, đồng thời đối chiếu tần suất với tổng lượt vượt và nối sang cơ cấu ngày.

**Làm sao biết AI không tự đặt số?** Ở bản thử, câu trả lời được tính theo mẫu. Khi tích hợp AI, máy chủ chạy các phép đo đã định nghĩa rồi gắn bằng chứng vào từng số. Không có kết quả kiểm tra thì không công bố mức chính xác.

**Tại sao 171 người lại có 172 lượt?** Một người có thể đến nhiều lần. COUNT và COUNT DISTINCT trả lời hai câu hỏi khác nhau.

**Có phải COVID hay nhiệt độ gây ra đỉnh?** 161 lượt có từ khóa là thông tin về thành phần. Quận cư trú và thời tiết là dữ liệu bối cảnh. Muốn suy luận nguyên nhân phải có thiết kế phân tích phù hợp và xử lý yếu tố gây nhiễu.

**Có thể giảm số ngày vượt bằng cách tăng ngưỡng tùy ý không?** Có. Vì vậy bài toán cố định số ngày chấp nhận tối đa và tìm mức nhỏ nhất thỏa ràng buộc, đồng thời hiện tổng phần vượt. Một quyết định đầu tư thực cần thêm ngân sách và năng lực thực tế.

**Bản thử đã dùng AI ở đâu?** Chưa gọi mô hình. Phần đã chạy gồm truy vấn xác định, phân rã biến động, quy tắc phát hiện, mô phỏng và báo cáo theo mẫu. Chức năng cần chứng minh thêm là hiểu câu hỏi tự do, chọn công cụ và trả kết quả có bằng chứng.

## 15. Tiêu chuẩn chốt bài

- Dữ liệu lấy từ đúng bản đã đối soát. Đơn vị, khoảng ngày, nhóm lượt và phiên bản rõ ràng trên ảnh, báo cáo và web.
- Mở độc lập trên máy trình chiếu, chạy lại ví dụ 08/03 và đặt lại kịch bản trong dưới ba phút, có phương án không cần mạng.
- Có thể chỉ vào ít nhất một phép nối, một công thức, một truy vấn, một kiểm tra dữ liệu và một kết quả mới so với dashboard cũ.
- Nếu ghi “trợ lý AI đã triển khai”, phải có minh chứng câu hỏi tự do chưa gắn nút, công cụ được gọi, số khớp nguồn, ca hỏi lại và ca bị từ chối. Nếu chưa, dùng tên “Bản thử phân tích và mô phỏng, thiết kế tích hợp trợ lý AI”.
- Chỉ phát hành sau khi nhóm kiểm tra quyền chia sẻ. Khi demo, giữ nguyên dữ liệu mô phỏng. Không dùng kết quả để ra quyết định điều trị.
