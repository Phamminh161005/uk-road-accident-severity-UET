"""Topic index for direct links to the analysis pages."""
import streamlit as st
from components.presentation import heading
from components.style import research_scope

research_scope()
heading("Phân tích chuyên sâu", "Phân tích chuyên sâu", "STATS19 · 2021–2025", model=True)
st.write("Chọn nội dung để xem kết quả, phạm vi dữ liệu và độ tin cậy của từng phân tích.")

topics = [
    ("speed", "Giới hạn tốc độ", "Tỷ lệ KSI trên đường 20 và 30 mph khác nhau bao nhiêu khi so sánh trên cùng phân bố đặc điểm?"),
    ("lighting", "Điều kiện chiếu sáng", "Khi trời tối, tỷ lệ KSI ở nơi đèn đang sáng và nơi không có đèn khác nhau thế nào?"),
    ("prediction", "Dự đoán mức độ nghiêm trọng", "Mô hình dự đoán KSI tốt đến đâu và những yếu tố nào đóng góp nhiều nhất?"),
    ("policy", "Chính sách 20 mph tại Wales", "Sau khi chính sách có hiệu lực, số vụ KSI tại Wales thay đổi ra sao so với mức dự kiến theo England?"),
]
for pair in (topics[:2], topics[2:]):
    for column, (page, label, question) in zip(st.columns(2), pair):
        with column.container(border=True, height="stretch"):
            st.subheader(label, anchor=False)
            st.write(question)
            st.page_link(f"views/{page}.py", label="Xem phân tích", icon=":material/arrow_forward:", icon_position="right")
