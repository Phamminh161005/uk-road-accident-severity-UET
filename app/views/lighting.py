import streamlit as st
from components.analysis_views import comparison
from components.presentation import heading, reading_note
from components.style import research_scope

research_scope()
heading("Điều kiện chiếu sáng và mức độ nghiêm trọng", "Mối liên hệ", "2021–2025", "Các vụ xảy ra khi trời tối", model=True)
comparison("RQ2")

reading_note("Trong các vụ xảy ra khi trời tối, mô hình so sánh nơi có đèn đang sáng với nơi không có đèn đường sau khi chuẩn hóa các đặc điểm được xét. Chênh lệch âm cho biết tỷ lệ ước tính thấp hơn ở nơi có đèn đang sáng.")

st.page_link("views/factors.py", label="Xem tỷ lệ theo đặc điểm vụ tai nạn")
st.page_link("views/results.py", label="Xem các phân tích khác", icon=":material/grid_view:")
