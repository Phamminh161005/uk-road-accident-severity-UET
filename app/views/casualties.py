"""Casualty-level comparisons with a separate denominator."""

import streamlit as st
from components.data import load_aggregate
from components.explorer import filter_period
from components.factor_views import explore
from components.presentation import heading

from src.analysis.exploration import PEOPLE as FACTORS

data, years, regions = filter_period(load_aggregate("casualty_factors"), "casualties")
heading("Mức độ thương tích của người thương vong", "Theo người thương vong", years, regions)
with st.sidebar:
    factor = st.selectbox("Đặc điểm", list(FACTORS))
st.write(
    "Mỗi bản ghi là một người thương vong. Tỷ lệ KSI tính theo mức thương tích của từng người trong nhóm."
)
if FACTORS[factor] == "casualty_type":
    st.caption(
        "Nhóm được xác định theo cách người đó tham gia giao thông. Người đi bộ được tính riêng, dù bị phương tiện nào va chạm."
    )
elif FACTORS[factor] == "casualty_vehicle_group":
    st.caption(
        "Với người đi bộ, đây là phương tiện va chạm với họ. Với người điều khiển và hành khách, đây là phương tiện họ sử dụng. Nhóm ô tô gồm cả taxi, xe thuê có tài xế và xe 8–16 chỗ hành khách."
    )
explore(data, "casualty", FACTORS, factor, "người", years, regions)
