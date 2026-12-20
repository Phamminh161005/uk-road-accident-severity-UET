"""Build workbooks on demand from the displayed data of a single run."""

from functools import partial
from io import BytesIO

import streamlit as st

KEY = "_page_export"


def start_export():
    st.session_state[KEY] = {"notes": [], "tables": []}


def context(label, value):
    st.session_state[KEY]["notes"].append((label, str(value)))


def add_table(name, frame):
    st.session_state[KEY]["tables"].append((name, frame))


def workbook(notes, tables):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    book = Workbook()
    book.remove(book.active)

    def sheet(title, columns, rows):
        ws = book.create_sheet(title)
        ws.freeze_panes = "A2"
        ws.append(list(columns))
        for row in rows:
            ws.append(list(row))
        ws.auto_filter.ref = ws.dimensions
        for col in ws.columns:
            width = max(len(str(cell.value or "")) for cell in col)
            limit = 84 if title == "Thông tin" else 48
            ws.column_dimensions[get_column_letter(col[0].column)].width = min(
                limit, max(16, width + 5)
            )
            for cell in col:
                if cell.data_type == "f":
                    cell.data_type = "s"
                if cell.row == 1:
                    cell.font = Font(bold=True, color="FFFFFF")
                    cell.fill = PatternFill("solid", fgColor="16374A")
                elif isinstance(cell.value, float):
                    cell.number_format = "#,##0.00##"
                cell.alignment = Alignment(vertical="center", wrap_text=True)
        ws.row_dimensions[1].height = 32

    def description(name, frame):
        for suffix, title in {
            "_tong_hop": "Kết quả DiD",
            "_thang": "Số liệu theo tháng",
            "_xu_huong": "Độ dốc trước chính sách và ước lượng DiD",
            "_sau": "Các giai đoạn sau chính sách",
            "_do_nhay": "So sánh các mẫu phân tích",
            "doi_chung": "Đối chứng trên toàn Wales",
            "cach_do": "KSI gốc và KSI điều chỉnh trên toàn Wales",
            "shap_tinh_huong": "Đóng góp vào điểm sau hiệu chuẩn (log-odds)",
        }.items():
            if name.endswith(suffix) and not name.startswith("tong_quan_"):
                return title
        return " · ".join(map(str, frame.columns[:5]))

    sheet(
        "Thông tin",
        ["Nội dung", "Chi tiết"],
        [
            ("Nguồn", "STATS19 · Bộ Giao thông Anh (DfT) · 2021–2025"),
            *notes,
            (
                "Cách đọc",
                "Ô trống biểu thị giá trị thiếu hoặc bị ẩn. Các cột ghi (%) dùng thang 0–100. Các số được làm tròn khi hiển thị.",
            ),
            *((f"Bảng {i}", description(name, frame)) for i, (name, frame) in enumerate(tables, 1)),
        ],
    )
    for i, (_, frame) in enumerate(tables, 1):
        clean = frame.astype(object).where(frame.notna(), None)
        sheet(f"Bảng {i}", frame.columns, clean.itertuples(index=False, name=None))
    out = BytesIO()
    book.save(out)
    return out.getvalue()


def finish_export(page):
    data = st.session_state.pop(KEY)
    if not data["tables"]:
        return
    with st.sidebar:
        st.divider()
        st.download_button(
            "Tải các bảng Excel",
            data=partial(workbook, data["notes"], data["tables"]),
            file_name=f"stats19_{page}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            icon=":material/download:",
            on_click="ignore",
            width="stretch",
        )
        st.caption(
            f"{len(data['tables'])} bảng theo lựa chọn hiện tại, gồm cả bảng trong các mục thu gọn. Trang tính đầu ghi phạm vi và bộ lọc."
        )
