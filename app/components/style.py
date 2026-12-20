"""Shared colours and text helpers so every page looks the same.

Colours mirror src/analysis/plots.py (Okabe-Ito, colour-blind safe; validated for light mode).
"""

from __future__ import annotations

KSI_COLOR = "#D55E00"
COUNTRY_COLORS = {"England": "#0072B2", "Wales": "#D55E00", "Scotland": "#009E73"}
COUNTRY_ORDER = ["England", "Wales", "Scotland"]
GRID_COLOR = "rgba(128,128,128,0.2)"


def fmt_int(x: float) -> str:
    """Vietnamese thousands separator: 513801 -> '513.801'."""
    return f"{x:,.0f}".replace(",", ".")


def fmt_pct(x: float, digits: int = 1) -> str:
    """0.2528 -> '25,3%'."""
    return f"{x * 100:.{digits}f}%".replace(".", ",")


def data_note(n: int, years: str, filters: str, unit: str = "vụ") -> str:
    """Footnote required on every chart: years, filters, unit, severity, N."""
    return (
        f"Dữ liệu: STATS19 {years} · Lọc: {filters} · Đơn vị: {unit} · "
        f"KSI đã điều chỉnh (DfT) · N = {fmt_int(n)}"
    )


COUNTRY_LABEL = "Quốc gia theo lực lượng cảnh sát ghi nhận"
COUNTRY_HELP = ("Các trang khám phá phân nhóm theo lực lượng cảnh sát ghi nhận vụ tai nạn. "
                "Trang chính sách Wales dùng mã địa bàn nơi xảy ra vụ tai nạn.")


def number_table(frame, digits=2, integers=()):
    """Format for display without converting numeric columns to text."""
    formats = {col: ("{:,.0f}" if col in integers else f"{{:,.{digits}f}}")
               for col in frame.select_dtypes(include="number")}
    return frame.style.format(formats, decimal=",", thousands=".", na_rep="—")


def research_scope():
    import streamlit as st

    st.sidebar.caption("Phân tích chuyên sâu sử dụng mẫu riêng của từng nghiên cứu. "
                       "Bộ lọc năm và quốc gia trong phần Khám phá dữ liệu không áp dụng ở đây.")
