"""Pure-Python OOXML (.docx) Executive Report Exporter for HealthScope AI.
Works on any Python 3.10+ runtime with ZERO external dependencies (no python-docx required)."""

from __future__ import annotations
import io
import zipfile
from xml.sax.saxutils import escape


def _w_p(text: str, style: str = "", bold: bool = False, color: str = "142F44", size_half_pt: int = 23, space_after: int = 100) -> str:
    t_esc = escape(text)
    ppr = f'<w:pPr><w:spacing w:after="{space_after}"/>' + (f'<w:pStyle w:val="{style}"/>' if style else "") + "</w:pPr>"
    rpr = f'<w:rPr><w:rFonts w:ascii="Segoe UI" w:hAnsi="Segoe UI" w:cs="Segoe UI"/><w:color w:val="{color}"/><w:sz w:val="{size_half_pt}"/><w:szCs w:val="{size_half_pt}"/>' + ("<w:b/>" if bold else "") + "</w:rPr>"
    return f'<w:p>{ppr}<w:r>{rpr}<w:t xml:space="preserve">{t_esc}</w:t></w:r></w:p>'


def _w_table(headers: list[str], rows: list[list[str]]) -> str:
    hdr_cells = "".join(
        f'<w:tc><w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="092D40"/><w:tcMar><w:top w:w="80" w:type="dxa"/><w:bottom w:w="80" w:type="dxa"/><w:left w:w="120" w:type="dxa"/><w:right w:w="120" w:type="dxa"/></w:tcMar></w:tcPr>'
        f'{_w_p(h, bold=True, color="FFFFFF", size_half_pt=20, space_after=0)}</w:tc>'
        for h in headers
    )
    body_rows = []
    for r_idx, r in enumerate(rows):
        fill = "F2F7F9" if r_idx % 2 == 1 else "FFFFFF"
        is_total = r and r[0] in ("Tổng", "Đạt mục tiêu tối thiểu")
        if is_total:
            fill = "E4F5F0"
        tcs = "".join(
            f'<w:tc><w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="{fill}"/><w:tcMar><w:top w:w="70" w:type="dxa"/><w:bottom w:w="70" w:type="dxa"/><w:left w:w="120" w:type="dxa"/><w:right w:w="120" w:type="dxa"/></w:tcMar></w:tcPr>'
            f'{_w_p(str(cell), bold=is_total or c_idx == 0, color="142F44", size_half_pt=20, space_after=0)}</w:tc>'
            for c_idx, cell in enumerate(r)
        )
        body_rows.append(f"<w:tr>{tcs}</w:tr>")
    return (
        '<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/>'
        '<w:tblBorders>'
        '<w:top w:val="single" w:sz="4" w:space="0" w:color="D0DCE5"/>'
        '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="092D40"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="E1EAF0"/>'
        '<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        "</w:tblBorders></w:tblPr>"
        f"<w:tr>{hdr_cells}</w:tr>"
        + "".join(body_rows)
        + "</w:tbl>"
    )


def build_report_docx(report: dict) -> bytes:
    """Render a frozen HealthScope AI report dictionary into valid .docx bytes."""
    inv = report["investigation"]
    sim = report["scenario"]
    blocks: list[str] = []

    blocks.append(_w_p(f"NHÓM 15 HEALTHCARE · HEALTHSCOPE AI · MÃ BÁO CÁO {report['report_id']}", bold=True, color="006E69", size_half_pt=19, space_after=60))
    blocks.append(_w_p(f"BÁO CÁO ĐIỀU HÀNH NGÀY {inv['focus_date_vn']} & KỊCH BẢN NĂNG LỰC TOÀN KỲ", bold=True, color="092D40", size_half_pt=32, space_after=80))
    blocks.append(
        _w_p(
            f"Phiên bản dữ liệu: {report['snapshot_id']} · Phiên bản KPI: {report['metric_version']} · "
            f"Tạo lúc: {report['created_at']} · Giờ địa phương Massachusetts (America/New_York)",
            color="526C7E",
            size_half_pt=19,
            space_after=180,
        )
    )

    # Section 1: Overview & Anomaly Detection
    blocks.append(_w_p("01. Tổng quan tiếp nhận & Điều tra biến động trong ngày", bold=True, color="092D40", size_half_pt=26, space_after=90))
    blocks.append(
        _w_p(
            f"Trong ngày {inv['focus_date_vn']}, toàn mạng lưới ghi nhận {inv['total_encounters']:,} lượt khám mọi loại, "
            f"trong đó có {inv['d5_intake']:,} lượt thuộc phạm vi tiếp nhận D5 ({inv['inpatient']:,} nội trú, "
            f"{inv['urgentcare']:,} khám khẩn, {inv['emergency']:,} cấp cứu) của {inv['unique_patients']:,} bệnh nhân duy nhất "
            f"tại {inv['unique_facilities']:,} cơ sở y tế. Số lượt mang mô tả liên quan COVID trong nhóm D5 là "
            f"{inv['covid_d5_text']:,}/{inv['d5_intake']:,} lượt (xét mọi loại khám là {inv['covid_all_text']:,}/{inv['total_encounters']:,} lượt — đếm theo văn bản mô tả, không đồng nhất với chẩn đoán xác nhận SNOMED KPI-07)."
        )
    )
    anom = inv["anomaly"]
    if anom["has_baseline"]:
        z_txt = f"{anom['robust_z']:.2f}" if anom["robust_z"] is not None else "Chưa chấm điểm (MAD = 0)"
        diff_med = inv["d5_intake"] - anom["median_28d"]
        tot_c = inv["contributions"][-1]
        blocks.append(
            _w_p(
                f"Kiểm định biến động 28 ngày lịch liền trước: (1) Theo trung vị nền ({anom['median_28d']} lượt/ngày, "
                f"MAD = {anom['mad_28d']} lượt/ngày), mức chênh là {diff_med:+.1f} lượt, điểm chuẩn hóa Z = {z_txt} → {anom['status_label']}. "
                f"(2) Theo trung bình nền ({tot_c['mean_28d']:.2f} lượt/ngày để cộng tính được các thành phần), tổng mức chênh là {tot_c['delta']:+.2f} lượt/ngày."
            )
        )
        contrib_rows = [
            [
                c["label"],
                f"{c['mean_28d']:.2f}",
                f"{c['current']:,}",
                f"{c['delta']:+.2f}",
            ]
            for c in inv["contributions"]
        ]
        blocks.append(_w_table(["Loại lượt tiếp nhận", "TB 28 ngày trước (lượt/ngày)", "Ngày chọn (lượt)", "Chênh lệch (lượt/ngày)"], contrib_rows))
        blocks.append(_w_p("", space_after=80))
    else:
        blocks.append(_w_p("Ngày chọn nằm ở đầu kỳ nên chưa đủ 28 ngày lịch liền trước để tính trung vị nền và bảng phân rã đóng góp."))

    # Section 2: Top Facilities, Counties & Weather
    blocks.append(_w_p("02. Phân bổ cơ sở tiếp nhận & Bối cảnh thời tiết theo quận cư trú", bold=True, color="092D40", size_half_pt=26, space_after=90))
    top_f = ", ".join(f"{x['name']} ({x['visits']} lượt)" for x in inv["top_facilities"][:3]) or "Không có lượt tiếp nhận"
    top_c = ", ".join(
        f"{x['county']} ({x['visits']} lượt · {x['temp_mean_c']:.1f}°C · tuyết {x['snowfall_cm']:.1f} cm)"
        for x in inv["top_counties"][:3]
    ) or "Không có lượt tiếp nhận"
    blocks.append(_w_p(f"• Cơ sở y tế đứng đầu theo số lượt tiếp nhận: {top_f}."))
    blocks.append(_w_p(f"• Quận cư trú đứng đầu & thời tiết tương ứng: {top_c}. (Lưu ý: Quận cư trú và cơ sở khám là hai chiều phân nhóm độc lập)."))

    # Section 3: Financial Analysis (KPI-13)
    blocks.append(_w_p("03. Phân tích chi phí và bảo hiểm chi trả của nhóm tiếp nhận (KPI-13)", bold=True, color="092D40", size_half_pt=26, space_after=90))
    fin = inv["finance_kpi13"]
    cov_str = f"{fin['coverage_pct']:.2f}%" if fin["coverage_pct"] is not None else "Không có mẫu số (null)"
    blocks.append(
        _w_p(
            f"Tổng phí cấp lượt (TOTAL_CLAIM_COST) của {inv['d5_intake']:,} lượt tiếp nhận trong ngày là ${fin['claim_usd']:,.2f} USD; "
            f"bảo hiểm chi trả (PAYER_COVERAGE) ${fin['paid_usd']:,.2f} USD; phần chênh lệch cấp lượt là ${fin['gap_usd']:,.2f} USD. "
            f"Tỷ lệ bảo hiểm chi trả theo KPI-13 đạt {cov_str} (tách biệt với KPI-14 chi phí toàn phần gồm cả thuốc và thủ thuật)."
        )
    )

    # Section 4: Full-period Scenario Simulation (851 days)
    blocks.append(_w_p("04. Mô phỏng năng lực tiếp nhận toàn kỳ 851 ngày (01/01/2018 – 30/04/2020)", bold=True, color="092D40", size_half_pt=26, space_after=90))
    blocks.append(
        _w_p(
            f"Phạm vi tách biệt: Toàn bộ {sim['observed_days']} ngày khảo sát. Với giả định nhu cầu tăng +{sim['growth_pct']}% mỗi ngày "
            f"(làm tròn nửa lên từng ngày, tổng {sim['total_simulated_visits']:,} lượt), để số ngày vượt ngưỡng không quá {sim['max_days']} ngày "
            f"thì ngưỡng tiếp nhận nguyên nhỏ nhất đạt mục tiêu là {sim['minimum']['capacity']} lượt/ngày "
            f"({sim['minimum']['days_over']} ngày vượt, tổng {sim['minimum']['excess']:,} lượt vượt). "
            f"Phương án đang thử nghiệm ở mức {sim['tested']['capacity']} lượt/ngày ghi nhận {sim['tested']['days_over']} ngày vượt "
            f"và {sim['tested']['excess']:,} tổng lượt vượt."
        )
    )
    sim_rows = [
        [
            f"{r['capacity']} lượt/ngày" + (" (Tối thiểu)" if r["capacity"] == sim["minimum"]["capacity"] else "") + (" (Đang thử)" if r["capacity"] == sim["tested"]["capacity"] else ""),
            f"{r['days_over']} ngày",
            f"{r['excess']:,} lượt",
            "Đạt" if r["meets_goal"] else "Chưa đạt",
        ]
        for r in sim["comparison_table"]
    ]
    blocks.append(_w_table(["Ngưỡng tiếp nhận", "Số ngày vượt (> K)", "Tổng lượt vượt", "Đánh giá mục tiêu"], sim_rows))
    blocks.append(_w_p("", space_after=80))

    # Section 5: AI Executive Narrative & Governance Limitations
    blocks.append(_w_p("05. Nhận định tổng hợp, Bằng chứng truy vết & Giới hạn sử dụng", bold=True, color="092D40", size_half_pt=26, space_after=90))
    blocks.append(_w_p(report["narrative"]))
    blocks.append(
        _w_p(
            "Giới hạn bắt buộc: Dữ liệu Synthea là dữ liệu mô phỏng phục vụ học phần Kho dữ liệu & Kinh doanh thông minh, "
            "không dùng để ra quyết định lâm sàng. Ngưỡng tiếp nhận đo theo lượt/ngày trên toàn mạng lưới, không quy đổi trực tiếp "
            "thành số giường bệnh thực tế hoặc định biên nhân sự khi chưa có thời gian chiếm giường theo ca và hàm chi phí.",
            color="526C7E",
            size_half_pt=20,
        )
    )
    blocks.append(
        _w_p(
            f"Mã bằng chứng đã kiểm chứng (Evidence IDs): {', '.join(report['evidence_ids'])} · Chế độ nhận định: {report['narrative_mode']}.",
            bold=True,
            color="006E69",
            size_half_pt=19,
        )
    )

    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        "<w:body>"
        + "".join(blocks)
        + '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1020" w:right="1020" w:bottom="1020" w:left="1134"/></w:sectPr>'
        "</w:body></w:document>"
    )

    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>"
    )

    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        "</Relationships>"
    )

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("word/document.xml", doc_xml)
    return buf.getvalue()
