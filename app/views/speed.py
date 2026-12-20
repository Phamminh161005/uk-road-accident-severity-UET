import streamlit as st
from components.analysis_views import comparison
from components.presentation import heading, reading_note
from components.style import research_scope

research_scope()
heading("Giới hạn tốc độ và mức độ nghiêm trọng", "Mối liên hệ", "2021–2025", "Đường 20 và 30 mph", model=True)
comparison("RQ1")

reading_note("Mô hình hồi quy logit phân số ước lượng tỷ lệ KSI điều chỉnh trên cùng phân bố các đặc điểm được xét. Chênh lệch bằng tỷ lệ ở nhóm 20 mph trừ nhóm 30 mph. Kết quả mô tả mối liên hệ, chưa xác định tác động của việc hạ giới hạn tốc độ.")

st.page_link("views/factors.py", label="Xem tỷ lệ theo đặc điểm vụ tai nạn")
st.page_link("views/results.py", label="Xem các phân tích khác", icon=":material/grid_view:")
