"""Shared page context, reading notes and table exports."""
from html import escape

import streamlit as st

from components.exports import add_table, context


def heading(title, *tags, model=False):
    context("Trang", title)
    context("Phạm vi", " · ".join(tags))
    with st.container(key="page_heading"):
        st.title(title, anchor=False)
        labels = "".join(f"<span>{escape(tag)}</span>" for tag in tags if tag)
        kind = "model" if model else "description"
        st.html(f'<div class="scope-line {kind}">{labels}</div>')


def reading_note(text):
    with st.expander("Cách đọc kết quả", icon=":material/info:"):
        st.write(text)


def result_table(styled, name):
    """Export only the displayed rows and columns, retaining missing values."""
    add_table(name, styled.data)
    st.dataframe(styled, hide_index=True, width="stretch")
    st.download_button(
        "Tải bảng CSV", styled.data.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"stats19_{name}.csv", mime="text/csv", icon=":material/download:",
        on_click="ignore", key=f"download_{name}",
        help="Tải bảng đang xem. Tệp giữ độ chính xác của số liệu và để trống các tỷ lệ bị ẩn.",
    )
