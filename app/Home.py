"""Entry point: streamlit run app/Home.py"""

import sys
from pathlib import Path

import streamlit as st
from components.exports import finish_export, start_export

# The Streamlit CLI adds app/ to the import path, while src/ lives at the project root.
root = str(Path(__file__).resolve().parents[1])
if root not in sys.path:
    sys.path.insert(0, root)

st.set_page_config(
    page_title="An toàn giao thông tại Great Britain", layout="wide", page_icon=":material/traffic:"
)
assets = Path(__file__).resolve().parent / "assets"
st.logo(str(assets / "brand.svg"), size="large")
st.html(assets / "dashboard.css")

pages = {
    "Tổng quan": [
        st.Page("views/home.py", title="Giới thiệu", icon=":material/home:", default=True),
        st.Page("views/overview.py", title="Số liệu tổng quan", icon=":material/dashboard:"),
    ],
    "Khám phá dữ liệu": [
        st.Page("views/map.py", title="Bản đồ", icon=":material/map:"),
        st.Page("views/time.py", title="Thời gian", icon=":material/schedule:"),
        st.Page("views/factors.py", title="Đặc điểm vụ tai nạn", icon=":material/bar_chart:"),
        st.Page("views/casualties.py", title="Người thương vong", icon=":material/groups:"),
    ],
    "Phân tích chuyên sâu": [
        st.Page("views/speed.py", title="Giới hạn tốc độ", icon=":material/speed:"),
        st.Page("views/lighting.py", title="Điều kiện chiếu sáng", icon=":material/lightbulb:"),
        st.Page(
            "views/prediction.py", title="Dự đoán mức độ nghiêm trọng", icon=":material/insights:"
        ),
        st.Page("views/policy.py", title="Chính sách 20 mph tại Wales", icon=":material/policy:"),
        # Keep the original /results address as a topic index for the home page.
        st.Page("views/results.py", title="Phân tích chuyên sâu", visibility="hidden"),
    ],
}
page = st.navigation(pages, expanded=True)
start_export()
page.run()
finish_export(page.url_path or "home")
