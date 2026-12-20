import streamlit as st
from components.analysis_views import prediction
from components.presentation import heading
from components.style import research_scope

research_scope()
heading("Dự đoán mức độ nghiêm trọng của tai nạn", "Dự đoán", "Kiểm tra trên dữ liệu năm 2025", "Đơn vị tính theo vụ", model=True)
st.write("Dùng đặc điểm hiện trường và phương tiện để xếp thứ tự rà soát các vụ tai nạn đã ghi nhận. Mô hình dự đoán mức độ nghiêm trọng khi tai nạn đã xảy ra.")
prediction()

st.page_link("views/results.py", label="Xem các phân tích khác", icon=":material/grid_view:")
