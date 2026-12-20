import streamlit as st
from components.policy import policy
from components.presentation import heading, reading_note
from components.style import research_scope

research_scope()
heading(
    "Đánh giá chính sách 20 mph tại Wales",
    "Đánh giá chính sách",
    "2021–2025",
    "Wales và England",
    model=True,
)
st.write(
    "Từ ngày 17/9/2023, Wales hạ giới hạn tốc độ mặc định từ 30 xuống 20 mph trên các tuyến đường thuộc diện áp dụng."
)
policy()

with st.expander("Cách xác định địa bàn"):
    st.caption(
        "Địa bàn được xác định theo mã hành chính của Văn phòng Thống kê Quốc gia Anh (ONS). "
        "Trong giai đoạn 2021–2025, một vụ xảy ra ở Wales do cảnh sát England ghi nhận. "
        "Trước khi lọc theo thời gian và loại đường, Wales có 15.788 vụ theo địa điểm và 15.787 vụ theo lực lượng ghi nhận."
    )

reading_note(
    "Phương pháp sai biệt kép dùng biến động tại England để ước tính mức dự kiến tại Wales. Chênh lệch âm nghĩa là mức quan sát thấp hơn mức dự kiến. Để diễn giải theo hướng nhân quả, cần xem xét giả định xu hướng song song và độ nhạy khi đổi nhóm đối chứng."
)

st.page_link("views/results.py", label="Xem các phân tích khác", icon=":material/grid_view:")
