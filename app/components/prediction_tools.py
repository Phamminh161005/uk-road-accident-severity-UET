"""Interactive use of the verified 2025 predictions and portable model."""

import json

import pandas as pd
import plotly.express as px
import streamlit as st

from components.data import load_aggregate
from components.explorer import LEVELS
from components.exports import context
from components.presentation import result_table
from components.style import fmt_int, fmt_pct, number_table

FEATURE_NAMES = {
    "number_of_vehicles": "Số phương tiện liên quan",
    "has_motorcycle": "Có xe máy",
    "has_pedal_cycle": "Có xe đạp",
    "speed_limit": "Giới hạn tốc độ",
    "urban_or_rural_area": "Khu vực",
    "junction_detail": "Loại giao lộ",
    "road_type": "Loại đường",
    "country": "Quốc gia theo lực lượng cảnh sát",
    "light_conditions": "Ánh sáng",
    "junction_control": "Điều khiển giao lộ",
    "has_car": "Có ô tô con, taxi hoặc xe khách nhỏ",
    "pedestrian_crossing": "Lối sang đường",
    "day_of_week": "Ngày trong tuần",
    "weather_conditions": "Thời tiết",
    "hour": "Giờ",
    "has_escooter": "Có phương tiện cá nhân có động cơ",
    "road_surface_conditions": "Mặt đường",
    "first_road_class": "Hạng đường",
    "has_heavy_goods": "Có xe tải trên 3,5 tấn",
    "month": "Tháng",
    "has_light_goods": "Có xe van hoặc xe tải đến 3,5 tấn",
    "has_bus_coach": "Có xe buýt hoặc xe khách",
}

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
OPTIONS = {
    **LEVELS,
    **dict(
        zip(
            DAYS,
            ["Thứ hai", "Thứ ba", "Thứ tư", "Thứ năm", "Thứ sáu", "Thứ bảy", "Chủ nhật"],
            strict=True,
        )
    ),
    "Central refuge - no other controls": "Đảo trú chân giữa đường",
    "Footbridge or subway": "Cầu vượt hoặc hầm đi bộ",
    "Human crossing control by other authorised person": "Có người hướng dẫn sang đường",
    "Human crossing control by school crossing patrol": "Có người hướng dẫn sang đường tại trường học",
    "No physical crossing facility within 50m": "Không có công trình sang đường trong 50 m",
    "Pedestrian light crossing (pelican or puffin or toucan or similar)": "Đèn dành cho người sang đường",
    "Pedestrian phase at traffic signal": "Pha đèn cho người đi bộ tại giao lộ",
    "Zebra crossing": "Vạch sang đường",
}
DEFAULTS = {
    "country": "England",
    "month": "6",
    "hour": "17",
    "day_of_week": "Friday",
    "first_road_class": "A",
    "road_type": "Single carriageway",
    "speed_limit": "30.0",
    "junction_detail": "T or staggered junction",
    "junction_control": "Give way or uncontrolled",
    "pedestrian_crossing": "No physical crossing facility within 50m",
    "light_conditions": "Daylight",
    "weather_conditions": "Fine no high winds",
    "road_surface_conditions": "Dry",
    "urban_or_rural_area": "Urban",
}


def capacity(split):
    st.subheader("Nếu chỉ có thể rà soát một phần hồ sơ?", anchor=False)
    st.write(
        "Chọn tỷ lệ hồ sơ có thể xem xét. Hệ thống lấy các vụ có điểm dự đoán cao nhất rồi đối chiếu với KSI điều chỉnh trong dữ liệu năm 2025."
    )
    table = load_aggregate("review_capacity")
    percent = st.slider("Tỷ lệ hồ sơ ưu tiên", 1, 100, 10, format="%d%%")
    context("Mức ưu tiên đang chọn", f"{percent}%")
    row = table.loc[table.percent.eq(percent)].iloc[0]
    a, b = st.columns(2)
    a.metric("Hồ sơ ưu tiên", fmt_int(row.n), help="Số vụ trong nhóm điểm cao nhất, làm tròn lên.")
    b.metric(
        "Tỷ lệ KSI trong nhóm",
        fmt_pct(row.rate, 2),
        help="Tổng KSI điều chỉnh của nhóm chia cho số hồ sơ trong nhóm.",
    )
    a.metric(
        "Độ bao phủ KSI",
        fmt_pct(row.coverage, 2),
        help="Tổng KSI điều chỉnh của nhóm chia cho tổng KSI điều chỉnh của toàn tập kiểm tra.",
    )
    b.metric(
        "Tỷ số so với toàn tập",
        f"{row.lift:.2f} lần".replace(".", ","),
        help="Tỷ lệ KSI của nhóm chia cho tỷ lệ KSI của toàn tập.",
    )
    st.write(
        f"Trong **{fmt_int(row.n)}** hồ sơ được chọn từ {fmt_int(split.n)} vụ, tổng KSI điều chỉnh tương đương khoảng **{fmt_int(row.mass)} vụ**. "
        f"Tỷ lệ KSI của toàn tập là {fmt_pct(split.adjusted_ksi, 2)}."
    )
    fig = px.line(
        table,
        x="percent",
        y="coverage",
        labels={"percent": "Tỷ lệ hồ sơ rà soát (%)", "coverage": "Độ bao phủ KSI"},
    )
    fig.update_traces(
        line_color="#0b7669", hovertemplate="Rà soát %{x}%<br>Bao phủ %{y:.2%}<extra></extra>"
    )
    fig.add_scatter(
        x=[0, 100],
        y=[0, 1],
        mode="lines",
        line={"dash": "dot", "color": "#526579"},
        hoverinfo="skip",
    )
    fig.add_scatter(
        x=[percent],
        y=[row.coverage],
        mode="markers",
        marker={"size": 12, "color": "#d55e00"},
        hoverinfo="skip",
    )
    fig.update_layout(
        showlegend=False,
        height=330,
        margin={"t": 20, "l": 10, "r": 15, "b": 20},
        separators=",.",
        yaxis_tickformat=".0%",
    )
    st.plotly_chart(fig, width="stretch")
    st.caption(
        "Đường xanh thể hiện thứ tự ưu tiên của XGBoost. Đường chấm là mức bao phủ kỳ vọng khi chọn ngẫu nhiên. Điểm cam là mức đang chọn. Hiệu chuẩn giữ nguyên thứ tự xếp hạng."
    )
    st.caption(
        "Số hồ sơ làm tròn lên. Nếu bằng điểm tại ranh giới, giữ thứ tự trong dữ liệu. Kết quả hồi cứu phục vụ rà soát hồ sơ, chưa đánh giá hiệu quả điều phối cấp cứu."
    )
    display = table.copy()
    display[["rate", "coverage"]] *= 100
    display.columns = [
        "Hồ sơ ưu tiên (%)",
        "Số vụ",
        "KSI ước tính",
        "Tỷ lệ KSI (%)",
        "Bao phủ (%)",
        "Tỷ số",
    ]
    result_table(number_table(display, integers=display.columns[:2]), "uu_tien_2025")


@st.cache_resource(max_entries=2)
def load_model(raw):
    from src.analysis.scenario import restore

    return restore(raw)


def label(field, value):
    if field == "speed_limit":
        return f"{float(value):g} mph"
    if field == "hour":
        return f"{int(value):02d}:00–{int(value):02d}:59"
    if field == "month":
        return f"Tháng {value}"
    return OPTIONS.get(value, value)


def scenario():
    from src.analysis.scenario import predict

    artifact = load_aggregate("scenario").iloc[0]
    schema = json.loads(artifact.schema)
    st.subheader("Ước tính KSI cho một vụ giả định", anchor=False)
    st.caption(
        f"XGBoost gồm {schema['trees']} cây. Các lựa chọn ban đầu chỉ là ví dụ. Mỗi lần thay đổi, kết quả bên dưới được tính lại."
    )
    values = {}
    with st.container(border=True):
        for title, fields in [
            ("Thời gian và địa bàn", ["country", "month", "day_of_week", "hour"]),
            (
                "Đường và giao lộ",
                [
                    "urban_or_rural_area",
                    "speed_limit",
                    "first_road_class",
                    "road_type",
                    "junction_detail",
                    "junction_control",
                    "pedestrian_crossing",
                ],
            ),
            (
                "Điều kiện môi trường",
                ["light_conditions", "weather_conditions", "road_surface_conditions"],
            ),
        ]:
            st.markdown(f"**{title}**")
            cols = st.columns(2)
            for i, field in enumerate(fields):
                options = schema["categories"][field]
                if field in ["hour", "month"]:
                    options = sorted(options, key=int)
                elif field == "day_of_week":
                    options = DAYS
                values[field] = cols[i % 2].selectbox(
                    FEATURE_NAMES[field],
                    options,
                    index=options.index(DEFAULTS[field]),
                    format_func=lambda v, k=field: label(k, v),
                    key="case_" + field,
                )
        st.markdown("**Phương tiện**")
        values["number_of_vehicles"] = st.number_input(
            "Tổng số phương tiện", min_value=1, max_value=schema["maximum"], value=2
        )
        types = schema["numeric"][1:]
        selected = st.multiselect(
            "Loại phương tiện có mặt trong vụ",
            types,
            default=["has_car", "has_motorcycle"],
            format_func=lambda f: FEATURE_NAMES[f].removeprefix("Có ").capitalize(),
        )
        values.update({k: int(k in selected) for k in types})
        st.caption(
            "Chọn mỗi loại một lần. Ví dụ, nếu có hai ô tô, nhập 2 và chỉ chọn ô tô. Có thể bỏ trống nếu tất cả phương tiện đều thuộc loại khác."
        )
    try:
        before, after, base, effects = predict(load_model(artifact.model), schema, values)
    except ValueError as exc:
        st.warning(str(exc))
        return
    st.subheader("Kết quả cho tình huống đang chọn", anchor=False)
    left, right = st.columns(2)
    left.metric("Trước hiệu chuẩn", fmt_pct(before, 2))
    context("Điểm trước và sau hiệu chuẩn", f"{fmt_pct(before,2)} → {fmt_pct(after,2)}")
    context("Giá trị tham chiếu (log-odds)", base)
    right.metric("Sau hiệu chuẩn", fmt_pct(after, 2))
    st.write(
        "Điểm sau hiệu chuẩn là ước lượng trung bình của KSI điều chỉnh cho tình huống này. "
        "Mô hình không xác định thương tích của một cá nhân hay xác suất xảy ra tai nạn."
    )
    st.caption(
        "Một số tổ hợp đầu vào có thể hiếm hoặc chưa xuất hiện trong dữ liệu. Thay đổi đầu vào chỉ cho biết phản ứng của mô hình, không xác định tác động của một can thiệp."
    )
    st.subheader("Những đặc điểm làm thay đổi điểm dự đoán", anchor=False)
    table = pd.DataFrame(
        [
            {
                "Biến": FEATURE_NAMES[k],
                "Giá trị": label(k, values[k])
                if k in DEFAULTS
                else (
                    str(values[k]) if k == "number_of_vehicles" else "Có" if values[k] else "Không"
                ),
                "Đóng góp": v,
            }
            for k, v in effects.items()
        ]
    ).sort_values("Đóng góp", key=lambda x: x.abs(), ascending=False)
    top = table.head(8).iloc[::-1]
    fig = px.bar(top, x="Đóng góp", y="Biến", orientation="h", custom_data=["Giá trị"])
    fig.update_traces(
        marker_color=["#c64e0a" if v > 0 else "#087769" for v in top["Đóng góp"]],
        hovertemplate="%{y} · %{customdata[0]}<br>Đóng góp: %{x:+.3f}<extra></extra>",
    )
    fig.add_vline(x=0, line_color="#526579")
    fig.update_layout(
        height=400,
        separators=",.",
        margin={"l": 10, "r": 15, "t": 10, "b": 25},
        yaxis_title=None,
        xaxis_title="Đóng góp sau hiệu chuẩn (log-odds)",
    )
    st.plotly_chart(fig, width="stretch")
    st.caption(
        "Tám biến có đóng góp lớn nhất theo trị tuyệt đối. Màu cam làm tăng điểm, xanh làm giảm điểm so với mức tham chiếu. Đóng góp có thể xuất hiện cả khi một loại phương tiện vắng mặt."
    )
    with st.expander("Cách tính và đóng góp của toàn bộ biến"):
        st.write(
            f"Giá trị tham chiếu sau hiệu chuẩn là {base:.4f} trên thang log-odds. "
            "Mỗi đóng góp TreeSHAP được nhân với hệ số góc hiệu chuẩn. Cộng tất cả đóng góp vào giá trị tham chiếu rồi áp dụng hàm logistic để thu được điểm sau hiệu chuẩn."
        )
        result_table(number_table(table, digits=4), "shap_tinh_huong")
