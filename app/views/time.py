"""Time-of-day and weekday patterns."""

import plotly.express as px
import streamlit as st
from components.data import load_aggregate
from components.explorer import check_rows, coverage, eligible_groups, filter_period
from components.exports import context
from components.presentation import heading, reading_note, result_table
from components.style import data_note, fmt_int, fmt_pct, number_table

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DAY_NAMES = ["Thứ hai", "Thứ ba", "Thứ tư", "Thứ năm", "Thứ sáu", "Thứ bảy", "Chủ nhật"]
data, years, regions = filter_period(load_aggregate("time_light"), "time")
heading("Tai nạn theo giờ và ngày trong tuần", "Theo vụ tai nạn", years, regions)
check_rows(data)
view = st.radio("Cách hiển thị", ["Giờ và ngày", "Theo giờ", "Theo thứ"], horizontal=True)
left, middle, right = st.columns(3)
daytype = left.selectbox("Nhóm ngày", ["Cả tuần", "Thứ hai đến thứ sáu", "Cuối tuần"])
lighting = middle.selectbox(
    "Ánh sáng",
    ["Tất cả", "Ban ngày", "Trời tối"],
    help="Dùng điều kiện ánh sáng được ghi nhận tại hiện trường. Tất cả bao gồm cả các vụ thiếu thông tin ánh sáng.",
)
first, last = right.slider("Giờ bắt đầu và giờ cuối", 0, 23, (0, 23), format="%d giờ")
days = (
    DAYS[:5] if daytype == "Thứ hai đến thứ sáu" else DAYS[5:] if daytype == "Cuối tuần" else DAYS
)
data = data.loc[data.day_of_week.isin(days) & data.hour.between(first, last)]
if lighting != "Tất cả":
    missing = data.loc[data.daylight.eq("(missing)"), "n"].sum()
    if missing:
        st.caption(
            f"Có {fmt_int(missing)} vụ thiếu thông tin ánh sáng trong khung giờ và nhóm ngày đã chọn."
        )
    data = data.loc[data.daylight.eq("Daylight" if lighting == "Ban ngày" else "Darkness")]
check_rows(data)
n = data.n.sum()
st.caption(
    f"{fmt_int(n)} vụ trong khung {first:02d}:00–{last:02d}:59 · {daytype} · Ánh sáng: {lighting.lower()}."
)
metric = st.radio("Chỉ số", ["Tỷ lệ KSI (%)", "Số vụ"], horizontal=True)
context("Thời gian", f"{view} · {daytype} · {first:02d}:00–{last:02d}:59 · Ánh sáng {lighting.lower()}")
keys = {"Giờ và ngày": ["day_of_week", "hour"], "Theo giờ": ["hour"], "Theo thứ": ["day_of_week"]}[
    view
]
groups = data.groupby(keys, observed=True)[["n", "ksi_adj"]].sum().reset_index()
groups["Số vụ"] = groups.n
groups["Tỷ lệ KSI (%)"] = (100 * groups.ksi_adj / groups.n).where(eligible_groups(groups))
day_labels = dict(zip(DAYS, DAY_NAMES, strict=True))
if "hour" in keys:
    groups = groups.sort_values("hour")
    groups["Giờ"] = groups.hour.astype(int)
if "day_of_week" in keys:
    groups = groups.sort_values("day_of_week", key=lambda s: s.map(DAYS.index), kind="stable")
    groups["Ngày"] = groups.day_of_week.map(day_labels)
counts_mode = metric == "Số vụ"
eligible = groups.dropna(subset=[metric])
if view == "Giờ và ngày":
    matrix = groups.pivot(index="day_of_week", columns="hour", values=metric).reindex(
        index=days, columns=range(first, last + 1)
    )
    counts = groups.pivot(index="day_of_week", columns="hour", values="n").reindex_like(matrix)
    matrix.index = [day_labels[d] for d in days]
    fig = px.imshow(
        matrix,
        aspect="auto",
        labels={"x": "Giờ trong ngày", "y": "", "color": metric},
        color_continuous_scale=["#ffeed5", "#e36a19", "#792800"],
    )
    detail = "" if counts_mode else "KSI điều chỉnh: %{z:.2f}%<br>"
    fig.update_traces(
        customdata=counts.to_numpy(),
        hoverongaps=False,
        xgap=1,
        ygap=1,
        hovertemplate="%{y}, %{x} giờ<br>" + detail + "Số vụ: %{customdata:,.0f}<extra></extra>",
    )
    fig.update_layout(
        coloraxis_colorbar={"orientation": "h", "y": 1.02, "yanchor": "bottom", "thickness": 12}
    )
    fig.update_xaxes(tickmode="linear", tick0=first, dtick=2 if last - first > 12 else 1)
else:
    axis = "Giờ" if view == "Theo giờ" else "Ngày"
    fig = px.bar(
        groups,
        x=axis,
        y=metric,
        custom_data=["n"],
        color_discrete_sequence=["#0b7970" if counts_mode else "#cf5808"],
    )
    detail = "" if counts_mode else "KSI điều chỉnh: %{y:.2f}%<br>"
    fig.update_traces(
        hovertemplate="%{x}"
        + (" giờ" if axis == "Giờ" else "")
        + "<br>"
        + detail
        + "Số vụ: %{customdata[0]:,.0f}<extra></extra>"
    )
    fig.update_yaxes(rangemode="tozero")
    if axis == "Giờ":
        fig.update_xaxes(dtick=2 if last - first > 12 else 1, tick0=first)
fig.update_layout(
    separators=",.",
    paper_bgcolor="white",
    plot_bgcolor="#edf3f6",
    height=430,
    margin={"t": 30, "l": 8, "r": 10, "b": 40},
)
if not eligible.empty:
    st.plotly_chart(fig, width="stretch")
    top = eligible.loc[eligible[metric].idxmax()]
    value = fmt_int(top.n) + " vụ" if counts_mode else fmt_pct(top.ksi_adj / top.n, 2)
    when = " · ".join(
        ([top["Ngày"]] if "Ngày" in groups else [])
        + ([f"{int(top.hour):02d}:00–{int(top.hour):02d}:59"] if "hour" in keys else [])
    )
    label = "Số vụ" if counts_mode else "Tỷ lệ KSI điều chỉnh"
    size = "" if counts_mode else f" (trên {fmt_int(top.n)} vụ)"
    st.write(f"**{when}** · {label} cao nhất trong các nhóm hiển thị là **{value}**{size}.")
else:
    st.info("Không có nhóm đủ điều kiện hiển thị tỷ lệ. Hãy xem số vụ hoặc mở rộng bộ lọc.")
st.caption(data_note(int(eligible.n.sum()), years, regions) + " · N tính trên các nhóm hiển thị.")
coverage(groups, "vụ", "ô có dữ liệu" if len(keys) == 2 else "nhóm")
with st.expander("Bảng số liệu theo lựa chọn"):
    cols = [c for c in ["Ngày", "Giờ", "Số vụ", "Tỷ lệ KSI (%)"] if c in groups]
    result_table(number_table(groups[cols], integers=["Giờ", "Số vụ"]), "gio_va_ngay")

reading_note(
    "Giờ 8 gồm các vụ từ 08:00 đến 08:59. Chế độ theo giờ gộp các ngày đã chọn, còn chế độ theo thứ gộp các giờ đã chọn. Tỷ lệ được tính lại từ tổng KSI điều chỉnh và số vụ trong mỗi nhóm. Cuối tuần gồm thứ bảy và chủ nhật. Ban ngày và trời tối dựa trên điều kiện ánh sáng tại hiện trường. Ô trống có thể do thiếu dữ liệu hoặc cỡ mẫu nhỏ."
)
