"""Overview page: headline counts, KSI rate and monthly trend (collision level)."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from components.data import load_overview
from components.explorer import filter_period
from components.exports import context
from components.presentation import heading, reading_note, result_table
from components.style import (
    COUNTRY_COLORS,
    COUNTRY_ORDER,
    GRID_COLOR,
    data_note,
    fmt_int,
    fmt_pct,
    number_table,
)

POLICY_DATE = pd.Timestamp("2023-09-17")
METRICS = {"Tỷ lệ KSI": "rate", "Số vụ": "collisions"}

df = load_overview()
sub, years_label, filters_label = filter_period(df, "overview")
heading("Tổng quan", "Theo vụ tai nạn", years_label, filters_label)
years, sel_countries = st.session_state["scope"]
if sub.empty:
    st.warning("Hãy chọn ít nhất một năm và một quốc gia hoặc đặt lại bộ lọc chung.")
    st.stop()

n = int(sub["collisions"].sum())
rate = sub["ksi_adj"].sum() / n

with st.container(key="key_metrics"):
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(
        ":material/directions_car: Số vụ tai nạn",
        fmt_int(n),
        help="Các vụ có người thương vong được cảnh sát ghi nhận.",
    )
    c2.metric(
        ":material/groups: Người thương vong",
        fmt_int(sub["casualties"].sum()),
        help="Tổng số người bị thương hoặc tử vong trong các vụ đã chọn.",
    )
    c3.metric(
        ":material/emergency: Vụ có người tử vong",
        fmt_int(sub["fatal"].sum()),
        help="Mỗi vụ có ít nhất một người tử vong được tính một lần.",
    )
    c4.metric(
        ":material/percent: Tỷ lệ KSI điều chỉnh",
        fmt_pct(rate, 2),
        help="Tổng giá trị KSI điều chỉnh chia cho số vụ trong phạm vi đã chọn.",
    )

raw = int(sub.ksi_raw.sum())
st.write(
    f"Trong {fmt_int(n)} vụ, có **{fmt_int(raw)} vụ KSI gốc** ({fmt_pct(raw / n, 2)}). "
    f"Sau điều chỉnh, số vụ KSI ước tính là **{fmt_int(sub.ksi_adj.sum())}** ({fmt_pct(rate, 2)})."
)

st.subheader("Diễn biến theo thời gian", anchor=False)
left, right = st.columns([3, 2])
metric_label = left.radio("Chỉ số", list(METRICS), horizontal=True)
metric = METRICS[metric_label]
granularity = right.radio("Kỳ tổng hợp", ["Tháng", "Quý", "Năm"], horizontal=True)
step = {"Tháng": 1, "Quý": 3, "Năm": 12}[granularity]
context("Kỳ tổng hợp", granularity)
indexed = metric == "collisions" and st.checkbox(
    "So sánh mức thay đổi của từng quốc gia (kỳ đầu = 100)"
)
if indexed:
    st.caption(
        "Mỗi quốc gia lấy số vụ kỳ đầu tiên được chọn làm mốc 100. Giá trị 110 nghĩa là số vụ cao hơn kỳ đầu 10%."
    )
keys = ["country", "collision_year", "period_month"]
columns = ["collisions", "casualties", "fatal", "ksi_adj", "ksi_raw"]
totals = (
    sub.assign(period_month=((sub.month - 1) // step) * step + 1)
    .groupby(keys, observed=True, as_index=False)[columns]
    .sum()
)
totals["period"] = pd.to_datetime(
    {"year": totals.collision_year, "month": totals.period_month, "day": 1}
)
totals = totals.sort_values(["country", "period"])
totals["rate"] = totals.ksi_adj / totals.collisions
totals["base100"] = (
    100 * totals.collisions / totals.groupby("country", observed=True).collisions.transform("first")
)
totals["Kỳ"] = totals.period.dt.strftime("%m/%Y" if step == 1 else "%Y")
if step == 3:
    totals["Kỳ"] = "Quý " + totals.period.dt.quarter.astype(str) + "/" + totals["Kỳ"]

timeline = pd.date_range(f"{years[0]}-01-01", f"{years[-1]}-12-01", freq=f"{step}MS")
value = "base100" if indexed else metric
axis = "Chỉ số (kỳ đầu = 100)" if indexed else metric_label
fig = go.Figure()
for country in COUNTRY_ORDER:
    if country not in sel_countries:
        continue
    d = totals.loc[totals.country.eq(country)].set_index("period").reindex(timeline)
    fig.add_trace(
        go.Scatter(
            x=d.index,
            y=[None if pd.isna(v) else float(v) for v in d[value]],
            connectgaps=False,
            name=country,
            mode="lines+markers" if step > 1 else "lines",
            line={"color": COUNTRY_COLORS[country], "width": 2.4},
            customdata=list(
                zip(d["Kỳ"], d.collisions, 100 * d.rate, d.ksi_adj, d.base100, strict=True)
            ),
            hovertemplate=f"<b>{country}</b> · %{{customdata[0]}}<br>Số vụ: %{{customdata[1]:,.0f}}"
            "<br>KSI ước tính: %{customdata[3]:,.2f}<br>Tỷ lệ KSI: %{customdata[2]:.2f}%"
            + ("<br>Chỉ số: %{customdata[4]:.1f}" if indexed else "")
            + "<extra></extra>",
        )
    )
policy = "Wales" in sel_countries and POLICY_DATE.year in years and step < 12
if policy:
    fig.add_vline(x=POLICY_DATE, line={"color": "gray", "width": 1, "dash": "dot"})
if indexed:
    fig.add_hline(y=100, line_dash="dot", line_color="#527084")
ticks = {"tickformat": "%m/%Y", "nticks": 5}
if step == 12 or (step == 3 and len(timeline) <= 8):
    ticks = {
        "tickmode": "array",
        "tickvals": timeline,
        "ticktext": [str(t.year) if step == 12 else f"Q{t.quarter}/{t.year}" for t in timeline],
    }
fig.update_layout(
    separators=",.",
    title=f"{axis} theo {granularity.lower()}",
    paper_bgcolor="white",
    plot_bgcolor="white",
    height=420,
    margin={"l": 10, "r": 10, "t": 75, "b": 10},
    legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "right", "x": 1},
    xaxis={"title": granularity, "gridcolor": GRID_COLOR, **ticks},
    yaxis={
        "title": axis,
        "tickformat": ".0%" if metric == "rate" else ",.0f",
        "gridcolor": GRID_COLOR,
        "rangemode": "normal" if indexed else "tozero",
    },
)
st.plotly_chart(fig, width="stretch")
if policy:
    st.caption(
        "Đường dọc nét đứt đánh dấu ngày 17/9/2023, khi Wales áp dụng giới hạn mặc định 20 mph trên các tuyến đường thuộc diện điều chỉnh."
    )
if years[-1] - years[0] + 1 != len(years):
    st.caption("Khoảng trống tương ứng với năm không được chọn.")
st.caption(data_note(n, years_label, filters_label))

with st.expander("Bảng số liệu theo " + granularity.lower()):
    table = totals[["Kỳ", "country", *columns]].copy()
    table.columns = [
        "Kỳ",
        "Quốc gia",
        "Số vụ",
        "Người thương vong",
        "Vụ có người tử vong",
        "Số vụ KSI điều chỉnh (ước tính)",
        "Số vụ KSI gốc",
    ]
    table["Tỷ lệ KSI điều chỉnh (%)"] = 100 * totals.rate
    table["Tỷ lệ KSI gốc (%)"] = 100 * totals.ksi_raw / totals.collisions
    if indexed:
        table[axis] = totals.base100
    result_table(
        number_table(table, integers=[*table.columns[2:5], "Số vụ KSI gốc"]),
        f"tong_quan_{step}_thang",
    )

annual = sub.groupby("collision_year")[columns].sum()
current = years[-1]
previous = current - 1
if previous in years:
    st.subheader(f"Năm {current} so với năm {previous}", anchor=False)
    now, before = annual.loc[current], annual.loc[previous]
    change = now.collisions - before.collisions
    pp = 100 * (now.ksi_adj / now.collisions - before.ksi_adj / before.collisions)
    delta = f"{pp:+.2f}".replace(".", ",")
    st.write(
        f"Trên các địa bàn đang chọn, số vụ thay đổi từ {fmt_int(before.collisions)} "
        f"lên {fmt_int(now.collisions)} vụ."
        if change > 0
        else f"Trên các địa bàn đang chọn, năm {previous} có {fmt_int(before.collisions)} vụ và năm {current} có {fmt_int(now.collisions)} vụ."
    )
    st.write(
        f"Mức thay đổi số vụ là **{fmt_pct(change / before.collisions, 2)}**. "
        f"Tỷ lệ KSI điều chỉnh thay đổi **{delta} điểm phần trăm** "
        f"({fmt_pct(before.ksi_adj / before.collisions, 2)} → {fmt_pct(now.ksi_adj / now.collisions, 2)})."
    )
else:
    st.caption(
        f"Để so sánh năm {current} với năm liền trước, chọn thêm năm {previous}."
        if previous in df.collision_year.values
        else "Dữ liệu bắt đầu từ năm 2021 nên chưa có năm liền trước để so sánh."
    )

reading_note(
    "Số vụ tính theo từng vụ tai nạn có người thương vong. Một vụ có thể liên quan đến nhiều người. Tỷ lệ KSI điều chỉnh của giai đoạn được tính bằng tổng KSI điều chỉnh chia cho tổng số vụ trong các năm và quốc gia đã chọn."
)

if "Wales" in sel_countries:
    st.page_link("views/policy.py", label="Xem kết quả đánh giá chính sách 20 mph tại Wales")
