"""Descriptive collision-level comparisons."""

import streamlit as st
from components.data import load_aggregate
from components.explorer import filter_period
from components.factor_views import explore
from components.presentation import heading

from src.analysis.exploration import ROAD as FACTORS

data, years, regions = filter_period(load_aggregate("road_factors"), "factors")
heading("Đặc điểm vụ tai nạn và tỷ lệ KSI", "Theo vụ tai nạn", years, regions)
with st.sidebar:
    factor = st.selectbox("Đặc điểm", list(FACTORS))
st.write("Tỷ lệ được tính trong số các vụ đã ghi nhận của từng nhóm.")
field = FACTORS[factor]
if field.startswith("has_"):
    st.caption(
        "Có ghi nhận nghĩa là ít nhất một trường hợp phù hợp xuất hiện trong vụ. Không ghi nhận có thể bao gồm trường hợp thiếu thông tin."
    )
if field == "min_driver_age_band":
    st.caption(
        "Tuổi nhỏ nhất trong số người điều khiển có thông tin tuổi, gồm cả người đi xe đạp. Mỗi vụ chỉ được tính một lần."
    )
elif field in ("has_young_driver", "has_older_driver"):
    st.caption("Chỉ xét người điều khiển phương tiện cơ giới theo cách phân nhóm của dự án.")
elif field == "has_car":
    st.caption("Nhóm ô tô gồm ô tô con, taxi, xe thuê có tài xế và xe khách 8–16 chỗ.")
elif field == "has_escooter":
    st.caption("Dữ liệu ghi nhận phương tiện cá nhân có động cơ, bao gồm xe trượt điện.")
explore(data, "road", FACTORS, factor, "vụ", years, regions)

if FACTORS[factor] == "speed_limit":
    st.page_link("views/speed.py", label="So sánh đường 20 và 30 mph sau chuẩn hóa")
elif FACTORS[factor] in ("light_conditions", "urban_or_rural_area"):
    st.page_link("views/lighting.py", label="So sánh điều kiện chiếu sáng theo khu vực")
else:
    st.page_link("views/results.py", label="Khám phá kết quả phân tích")
