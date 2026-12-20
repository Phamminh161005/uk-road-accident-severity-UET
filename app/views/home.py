"""Introduction and task-based navigation for the road safety dashboard."""

from base64 import b64encode
from pathlib import Path

import streamlit as st
from components.data import load_overview
from components.style import fmt_int, fmt_pct

assets = Path(__file__).resolve().parents[1] / "assets"
art = b64encode((assets / "road.svg").read_bytes()).decode("ascii")
css = (assets / "intro.css").read_text(encoding="utf-8-sig")
st.html("<style>" + css.replace("ROAD_ART", "data:image/svg+xml;base64," + art) + "</style>")

data = load_overview()
years = f"{data.collision_year.min()}–{data.collision_year.max()}"
with st.container(key="intro"):
    st.html(f'<div class="scope">STATS19 &nbsp; / &nbsp; GREAT BRITAIN &nbsp; / &nbsp; {years}</div>')
    st.title("Mức độ nghiêm trọng của tai nạn giao thông đường bộ", anchor=False)
    st.html(
        '<div class="summary">Công cụ dành cho người phân tích an toàn giao thông. Tìm nơi và thời điểm tập trung nhiều vụ tai nạn, '
        'so sánh mức độ thương tích và xem kết quả đánh giá chính sách '
        'giới hạn tốc độ 20 mph tại Wales.</div>'
    )
    st.page_link("views/overview.py", label="Xem tổng quan", icon=":material/arrow_forward:",
                 icon_position="right")

with st.container(key="stats"):
    n = data.collisions.sum()
    stats = [
        (fmt_int(n), "Vụ tai nạn"),
        (fmt_int(data.casualties.sum()), "Người thương vong"),
        (fmt_int(data.fatal.sum()), "Vụ có người tử vong"),
        (fmt_pct(data.ksi_adj.sum() / n, 2), "Tỷ lệ KSI điều chỉnh"),
    ]
    items = "".join(f"<div><strong>{value}</strong><span>{label}</span></div>" for value, label in stats)
    st.html(
        f'<div class="numbers">{items}</div>'
        '<div class="note">Trong các vụ có người thương vong được cảnh sát ghi nhận tại '
        'England, Wales và Scotland, ước tính khoảng 1 trong 4 vụ có người tử vong '
        'hoặc bị thương nặng (KSI).</div>'
    )


def topic(key, path, title, description, links):
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        'stroke="#134456" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round">'
        f'<path d="{path}"/></svg>'
    )
    icon = b64encode(svg.encode()).decode("ascii")
    with st.container(key="topic_" + key):
        st.html(f"""
            <div class="badge" aria-hidden="true">
                <img width="25" height="25" alt="" src="data:image/svg+xml;base64,{icon}">
            </div>
            <div class="topic-name" role="heading" aria-level="3">{title}</div>
            <div class="desc">{description}</div>
        """)
        for page, label in links:
            st.page_link(f"views/{page}.py", label=label, icon=":material/arrow_forward:",
                         icon_position="right", width="stretch")


with st.container(key="explore"):
    st.header("Bạn muốn tìm hiểu điều gì?", anchor=False)
    location, groups, research = st.columns(3)
    with location:
        topic(
            "map", "M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0ZM15 10a3 3 0 1 1-6 0 3 3 0 1 1 6 0Z",
            "Địa điểm và thời gian",
            "Tìm khu vực, ngày trong tuần và khung giờ có nhiều vụ hoặc tỷ lệ KSI cao.",
            [("map", "Xem bản đồ"), ("time", "Xem theo giờ và ngày")],
        )
    with groups:
        topic(
            "compare", "M4 4v16h17M8 16v-4m5 4V5m5 11V9",
            "So sánh các nhóm",
            "So sánh KSI theo giới hạn tốc độ, ánh sáng hoặc theo tuổi và vai trò của người bị nạn.",
            [("factors", "Đặc điểm vụ tai nạn"), ("casualties", "Người thương vong")],
        )
    with research:
        topic(
            "research", "M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0Zm-2 5 6 6M7 12l3-4 2 2 2-3",
            "Phân tích chuyên sâu",
            "Xem các yếu tố liên quan đến KSI, khả năng dự đoán và đánh giá chính sách 20 mph.",
            [("results", "Khám phá kết quả phân tích")],
        )

with st.expander("Hướng dẫn sử dụng", icon=":material/explore:"):
    st.markdown("""
1. Mở **Số liệu tổng quan** và chọn năm, quốc gia ở thanh bên. Trên điện thoại, nhấn nút mở thanh bên ở góc trên bên trái.
2. Mở **Bản đồ** hoặc **Thời gian** để tìm nơi và thời điểm có nhiều vụ. Chuyển sang tỷ lệ KSI để xem mức độ nghiêm trọng.
3. Trong **Đặc điểm vụ tai nạn** hoặc **Người thương vong**, bật **So sánh hai nhóm**. Chọn thêm một đặc điểm nếu muốn so sánh trong cùng điều kiện.
4. Mở **Phân tích chuyên sâu** để đọc kết quả mô hình. Mỗi phân tích có phạm vi riêng, độc lập với bộ lọc chung.
""")
with st.expander("KSI là gì và dữ liệu được tính như thế nào?"):
    st.markdown("""
**KSI gốc.** Một vụ thuộc nhóm KSI (Killed or Seriously Injured) nếu có ít nhất một người
tử vong hoặc bị thương nặng.

**KSI điều chỉnh.** Để giảm ảnh hưởng của khác biệt trong cách cảnh sát ghi nhận thương tích,
mỗi vụ có người tử vong nhận giá trị 1. Các vụ còn lại dùng xác suất xếp mức nặng do Bộ Giao thông
Anh (DfT) cung cấp. Tỷ lệ KSI điều chỉnh bằng trung bình các giá trị này trong nhóm.

**Phạm vi so sánh.** Trang Người thương vong tính theo thương tích của từng người.
Các tỷ lệ theo vụ mô tả mức độ nghiêm trọng trong những vụ đã ghi nhận.
Dữ liệu không cho biết nguy cơ gặp tai nạn trên mỗi chuyến đi.

""")

st.caption("Nguồn dữ liệu · Bộ Giao thông Anh (DfT) · [STATS19, 2021–2025](https://www.gov.uk/government/statistical-data-sets/road-safety-open-data)")
