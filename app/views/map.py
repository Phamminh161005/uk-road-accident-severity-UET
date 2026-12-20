"""Geographic aggregation on a 20 km grid."""

import pandas as pd
import streamlit as st
from components.data import load_aggregate
from components.explorer import LEVELS, check_rows, coverage, eligible_groups, filter_period
from components.exports import context
from components.grid import grid_chart
from components.presentation import heading, reading_note, result_table
from components.style import data_note, fmt_int, fmt_pct, number_table

all_cells = load_aggregate("map_districts")
data, years, country = filter_period(all_cells, "map")
heading("Bản đồ tai nạn theo ô lưới", "Theo vụ tai nạn", years, country)
check_rows(data)
details = []
districts = st.multiselect(
    "Địa phương (mã ONS)",
    sorted(data.district.unique()),
    placeholder="Tất cả địa phương trong phạm vi đã chọn",
    help="Tên theo bảng mã DfT. Nếu thiếu tên, bộ lọc hiển thị mã gốc.",
)
if districts:
    data = data.loc[data.district.isin(districts)]
    details.append(", ".join(districts))
with st.sidebar:
    for column, title in [
        ("collision_severity", "Mức độ gốc"),
        ("road_type", "Loại đường"),
        ("weather_conditions", "Thời tiết"),
    ]:
        options = sorted(all_cells[column].unique())
        chosen = st.multiselect(
            title, options, default=options, format_func=lambda x: LEVELS.get(x, x), key=column
        )
        data = data.loc[data[column].isin(chosen)]
        if len(chosen) != len(options):
            details.append(title + " " + ", ".join(LEVELS.get(x, x) for x in chosen))
check_rows(data)
if set(data.collision_severity) == {"Fatal"}:
    st.info(
        "Mỗi vụ có người tử vong nhận giá trị KSI bằng 1. Khi chỉ chọn các vụ này, tỷ lệ luôn bằng 100% ở các ô đủ điều kiện. Hãy xem số vụ để so sánh giữa các ô."
    )
keys = ["east_cell", "north_cell"]
context("Bộ lọc bản đồ", " · ".join(details) or "Tất cả")
missing = data.loc[data.east_cell.isna(), "n"].sum()
if missing:
    st.caption(
        f"Trong {fmt_int(data.n.sum())} vụ đã chọn, {fmt_int(missing)} vụ thiếu tọa độ nên không thể đặt lên bản đồ."
    )
valid = data.dropna(subset=keys)
if valid.empty:
    st.warning("Không có vụ nào đủ tọa độ. Hãy mở rộng bộ lọc.")
    st.stop()
cells = valid.groupby(keys, observed=True)[["n", "ksi_adj"]].sum().reset_index()
cells = cells.merge(load_aggregate("map_grid"), on=keys, validate="one_to_one", how="left")
cells["Ô"] = cells.east_cell.astype(str) + " · " + cells.north_cell.astype(str)
cells["Số vụ"] = cells.n
cells["Tỷ lệ KSI (%)"] = (100 * cells.ksi_adj / cells.n).where(eligible_groups(cells))
left, right = st.columns(2)
metric = left.radio("Màu của ô", ["Số vụ", "Tỷ lệ KSI (%)"], horizontal=True)
mode = right.radio("Chế độ xem", ["Lưới ngoại tuyến", "Bản đồ nền"], horizontal=True)
online = mode == "Bản đồ nền"
shown = (
    cells.dropna(subset=[metric])
    .sort_values([metric, "n", "Ô"] if metric != "Số vụ" else ["n", "Ô"], ascending=False)
    .copy()
)
st.write(
    f"**{fmt_int(shown.n.sum())} vụ** trong **{fmt_int(len(shown))} ô** đang hiển thị. "
    "Mỗi ô rộng 20 km × 20 km. Màu đậm hơn biểu thị giá trị cao hơn."
)
if metric == "Tỷ lệ KSI (%)":
    coverage(cells, "vụ", "ô lưới")
if shown.empty:
    st.info("Không có ô đủ cỡ mẫu để hiển thị tỷ lệ KSI. Bạn có thể xem số vụ.")
else:
    if online:
        st.caption(
            "Bản đồ nền cần Internet. Nếu không tải được bản đồ, hãy chọn Lưới ngoại tuyến. Điểm màu nằm ở tâm ô."
        )
    else:
        st.caption(
            "Lưới theo hệ tọa độ quốc gia Anh. Ô trống có thể nằm ngoài khu vực đã chọn, không có vụ hoặc không đủ mẫu."
        )
    shown["Chi tiết"] = [
        f"Ô {cell} · {fmt_int(n)} vụ<br>KSI điều chỉnh: "
        + (fmt_pct(rate / 100, 2) if pd.notna(rate) else "Ẩn do cỡ mẫu nhỏ")
        for cell, n, rate in zip(shown["Ô"], shown.n, shown["Tỷ lệ KSI (%)"], strict=True)
    ]
    choices = shown["Ô"].tolist()

    def pick_cell():
        points = st.session_state["grid_plot"].selection.points
        if points:
            cell = points[-1].get("customdata")
            if cell in choices:
                st.session_state["grid_choice"] = cell

    chart, panel = st.columns([1.5, 1], gap="medium")
    chart.plotly_chart(
        grid_chart(shown, metric, online),
        width="stretch",
        key="grid_plot",
        on_select=pick_cell,
        selection_mode="points",
    )
    with panel:
        st.subheader("Xếp hạng ô lưới", anchor=False)
        if metric == "Số vụ":
            st.caption(
                "Thang màu logarit giúp phân biệt các ô có số vụ chênh lệch lớn. Chú giải ghi số vụ thực tế."
            )
        st.caption(
            "Chọn tâm ô trên hình hoặc chọn trong danh sách dưới đây. Các ô được xếp từ cao xuống thấp theo chỉ số đang xem."
        )
        if st.session_state.get("grid_choice") not in choices:
            st.session_state.pop("grid_choice", None)
        names = {
            key: f"{i}. Ô {key}  ·  {fmt_int(n)} vụ"
            for i, (key, n) in enumerate(zip(choices, shown.n, strict=True), start=1)
        }
        selected = st.selectbox(
            "Chi tiết ô lưới", choices, format_func=names.get, key="grid_choice"
        )
        row = shown.loc[shown["Ô"].eq(selected)].iloc[0]
        where = valid.loc[valid.east_cell.eq(row.east_cell) & valid.north_cell.eq(row.north_cell)]
        areas = where.groupby("district").n.sum().sort_values(ascending=False)
        rate = (
            fmt_pct(row.ksi_adj / row.n, 2)
            if eligible_groups(shown).loc[row.name]
            else "Ẩn do cỡ mẫu nhỏ"
        )
        st.write(f"**Ô {selected}** · {fmt_int(row.n)} vụ · Tỷ lệ KSI điều chỉnh: **{rate}**.")
        st.caption("Địa phương có vụ được ghi nhận trong ô")
        for area, count in areas.head(5).items():
            st.write(f"{area} · **{fmt_int(count)} vụ**")
        if len(areas) > 5:
            with st.expander(f"Xem {len(areas) - 5} địa phương còn lại"):
                for area, count in areas.iloc[5:].items():
                    st.write(f"{area} · {fmt_int(count)} vụ")
st.caption(
    data_note(int(shown.n.sum()), years, ", ".join([country, *details]))
    + " · N tính trên các ô có giá trị hiển thị."
)
with st.expander("Bảng xếp hạng theo ô lưới"):
    table = pd.concat([shown, cells.loc[cells[metric].isna()]])[
        keys + ["Số vụ", "Tỷ lệ KSI (%)"]
    ].rename(columns={"east_cell": "Cột lưới", "north_cell": "Hàng lưới"})
    if metric == "Số vụ":
        coverage(cells, "vụ", "ô lưới")
    st.caption(
        "Cột tăng từ tây sang đông, hàng tăng từ nam lên bắc. Các ô không đủ mẫu vẫn có số vụ trong bảng."
    )
    result_table(number_table(table, integers=["Cột lưới", "Hàng lưới", "Số vụ"]), "o_luoi")
reading_note(
    "Một ô có thể nằm trên nhiều địa bàn. Khi lọc địa phương, chỉ các vụ thuộc địa phương đã chọn được tính. "
    "Tỷ lệ KSI cho biết mức độ nghiêm trọng trong những vụ có tọa độ. Để đánh giá rủi ro trên mỗi chuyến đi cần thêm dữ liệu lưu lượng."
)
