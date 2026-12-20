"""Research results read from versioned aggregate snapshots."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from components.data import load_aggregate
from components.exports import context
from components.prediction_tools import FEATURE_NAMES, capacity, scenario
from components.presentation import reading_note, result_table
from components.research_checks import calibration
from components.style import KSI_COLOR, fmt_int, number_table


def vn(value, digits=2):
    return f"{value:.{digits}f}".replace(".", ",").replace("-", "−")


def comparison(rq):
    lighting = rq == "RQ2"
    source = f"research_{rq.lower()}"
    data = load_aggregate(source)
    counts = load_aggregate(source + "_counts")
    options = {
        "Toàn bộ mẫu đủ thông tin": "complete",
        "Nhóm có ít nhất 10 vụ ở mỗi điều kiện": "common_support",
    }
    sample = options[st.selectbox("Mẫu phân tích", list(options))]
    context("Mẫu chính", next(k for k,v in options.items() if v==sample))
    areas = {"Tất cả": "all", "Thành thị": "Urban", "Nông thôn": "Rural"}
    if lighting:
        chosen = st.selectbox("Khu vực", list(areas))
        context("Khu vực chính", chosen)
        counts = counts.loc[counts.area.eq(areas[chosen])]
        subset = data.loc[data.area.eq(areas[chosen])]
        names = ["Không có đèn", "Đèn đang sáng"]
        arm, order = "lit", [0, 1]
        keys = ["no_lighting", "lights_lit"]
        direction = "Đèn đang sáng trừ không có đèn"
    else:
        subset = data
        names = ["Đường 30 mph", "Đường 20 mph"]
        arm, order = "mph", [30, 20]
        keys = ["30_mph", "20_mph"]
        direction = "20 mph trừ 30 mph"
    estimates = subset.loc[subset["sample"].eq(sample)].set_index("metric")
    diff = estimates.loc[estimates.index.str.endswith("_pp")].iloc[0]
    st.subheader("Chênh lệch tỷ lệ KSI điều chỉnh sau chuẩn hóa", anchor=False)
    st.write(
        f"**{vn(diff.value)} điểm phần trăm** · Khoảng tin cậy 95% từ {vn(diff.lower)} đến {vn(diff.upper)} điểm phần trăm."
    )
    st.caption(
        f"{direction} · {fmt_int(diff.n)} vụ · Sai số chuẩn phân cụm theo {int(diff.clusters)} lực lượng cảnh sát."
    )
    if diff.lower <= 0 <= diff.upper:
        st.info(
            "Khoảng tin cậy bao gồm 0. Dữ liệu trong mẫu này chưa xác định rõ chiều chênh lệch."
        )
    else:
        st.write(
            f"Trên cùng phân bố đặc điểm, tỷ lệ ước tính ở nhóm {names[1].lower()} "
            f"{'thấp' if diff.value < 0 else 'cao'} hơn nhóm {names[0].lower()}. Đây là mối liên hệ trong các vụ đã ghi nhận."
        )
    stages = [("selected", "Ban đầu"), ("complete", "Đủ thông tin")]
    if sample == "common_support":
        stages.append((sample, "Đủ 10 vụ mỗi bên"))
    rows = []
    for code, label in stages:
        obs = counts.loc[counts["sample"].eq(code)].set_index(arm).loc[order]
        a, b = obs.ksi_pct
        rows.append([label, int(obs.n.sum()), a, b, b - a])
    a, b = estimates.loc[keys, "value"]
    rows.append(["Sau chuẩn hóa", int(diff.n), a, b, diff.value])
    stages_df = pd.DataFrame(
        rows,
        columns=[
            "Giai đoạn",
            "Số vụ",
            names[0] + " (%)",
            names[1] + " (%)",
            "Chênh lệch (điểm phần trăm)",
        ],
    )
    if lighting:
        st.subheader("So sánh theo khu vực", anchor=False)
        effects = data.loc[data.metric.str.endswith("_pp")].copy()
        effects["Khu vực"] = effects.area.map({v: k for k, v in areas.items()})
        fig = go.Figure()
        for code, title, color, offset in [
            ("complete", "Đủ thông tin", "#087769", 0.12),
            ("common_support", "Đủ 10 vụ mỗi bên", KSI_COLOR, -0.12),
        ]:
            part = effects.loc[effects["sample"].eq(code)]
            fig.add_scatter(
                x=part.value,
                y=part.area.map({"all": 2, "Urban": 1, "Rural": 0}) + offset,
                mode="markers",
                marker={
                    "size": 11 if code == sample else 8,
                    "color": color,
                    "symbol": "circle" if code == sample else "diamond-open",
                },
                name=title,
                customdata=part[["Khu vực", "lower", "upper", "n"]].to_numpy(),
                error_x={
                    "type": "data",
                    "symmetric": False,
                    "array": part.upper - part.value,
                    "arrayminus": part.value - part.lower,
                },
                hovertemplate="%{customdata[0]} · %{customdata[3]:,.0f} vụ<br>Chênh lệch: %{x:.2f}<br>KTC 95%: %{customdata[1]:.2f} đến %{customdata[2]:.2f}<extra></extra>",
            )
        fig.add_vline(x=0, line_dash="dot", line_color="#445c70")
        fig.update_yaxes(
            tickvals=[0, 1, 2],
            ticktext=["Nông thôn", "Thành thị", "Tất cả"],
            range=[-0.4, 2.4],
            automargin=True,
        )
        fig.update_xaxes(title="Chênh lệch (điểm phần trăm)")
    else:
        st.subheader("Từ số liệu quan sát đến ước lượng chuẩn hóa", anchor=False)
        fig = go.Figure()
        for name, color, key in zip(names, ["#087769", KSI_COLOR], keys, strict=True):
            row = estimates.loc[key]
            fig.add_bar(
                name=name,
                x=stages_df["Giai đoạn"],
                y=stages_df[name + " (%)"],
                marker_color=color,
                error_y={
                    "type": "data",
                    "symmetric": False,
                    "array": [0] * len(stages) + [row.upper - row.value],
                    "arrayminus": [0] * len(stages) + [row.value - row.lower],
                },
                hovertemplate="%{x}<br>" + name + ": %{y:.2f}%<extra></extra>",
            )
        fig.update_yaxes(title="Tỷ lệ KSI điều chỉnh (%)", rangemode="tozero")
    fig.update_layout(
        separators=",.",
        height=360,
        legend={"orientation": "h", "y": 1.05, "yanchor": "bottom"},
        paper_bgcolor="white",
        plot_bgcolor="white",
        margin={"l": 10, "r": 12, "b": 25, "t": 70},
    )
    st.plotly_chart(fig, width="stretch")
    if lighting:
        st.caption(
            "Mỗi điểm biểu thị chênh lệch sau chuẩn hóa, thanh ngang là khoảng tin cậy 95%. Biểu đồ giữ cả ba phạm vi để đối chiếu. Bảng dưới dùng khu vực đã chọn."
        )
        terms = load_aggregate("research_rq2_terms")
        term = terms.loc[terms["sample"].eq(sample) & terms.term.str.startswith("lit:")].iloc[0]
        st.write(
            f"Mô hình kiểm tra xem mối liên hệ giữa chiếu sáng và KSI có khác giữa thành thị và nông thôn hay không. "
            f"Kiểm định Wald cho hệ số tương tác trên thang logit có p = **{vn(term.p, 3)}**. "
            "Ở ngưỡng 5%, chưa đủ bằng chứng để kết luận mối liên hệ khác nhau giữa hai khu vực."
        )
        st.subheader("Tỷ lệ theo từng bước phân tích", anchor=False)
    else:
        st.caption(
            "Thanh sai số ở bước sau chuẩn hóa biểu thị khoảng tin cậy 95% cho từng tỷ lệ ước tính."
        )
    result_table(number_table(stages_df, integers=["Số vụ"]), rq.lower() + "_cac_buoc")
    st.caption(
        "Mỗi dòng dùng tổng số vụ của hai nhóm. Các tỷ lệ quan sát dùng mẫu số riêng của mỗi nhóm. Bước cuối ước lượng cả hai tỷ lệ trên cùng mẫu bằng hồi quy logit phân số."
    )
    with st.expander("Độ nhạy và phạm vi so sánh"):
        controls = (
            "quốc gia, năm, hạng đường, loại đường, khu vực, loại giao lộ, tháng và khung giờ"
        )
        if lighting:
            controls += ", cùng với giới hạn tốc độ, thời tiết và tình trạng mặt đường"
        st.write(
            f"Mô hình xét đồng thời {controls}. Để chuẩn hóa, mô hình lần lượt dự đoán cho toàn bộ "
            "mẫu đã chọn ở từng điều kiện rồi lấy trung bình. Vì vậy, cả hai tỷ lệ chuẩn hóa đều dùng "
            f"cùng {fmt_int(diff.n)} vụ, dù số vụ thực tế ở hai nhóm khác nhau."
        )
        observed = counts.loc[counts["sample"].eq(sample)].set_index(arm).loc[order]
        rates = estimates.loc[keys]
        detail = pd.DataFrame(
            {
                "Điều kiện": names,
                "Số vụ quan sát": observed.n.to_numpy(),
                "KSI quan sát (%)": observed.ksi_pct.to_numpy(),
                "KSI sau chuẩn hóa (%)": rates.value.to_numpy(),
                "Cận dưới 95% (%)": rates.lower.to_numpy(),
                "Cận trên 95% (%)": rates.upper.to_numpy(),
            }
        )
        st.caption(
            "Cả hai cột tỷ lệ dùng KSI điều chỉnh của DfT. Khoảng tin cậy áp dụng cho tỷ lệ sau chuẩn hóa."
        )
        result_table(number_table(detail, integers=["Số vụ quan sát"]), rq.lower() + "_tung_nhom")
        criteria = "quốc gia, năm, hạng đường, loại đường và khu vực"
        if lighting:
            criteria += ", giới hạn tốc độ và khung giờ bốn tiếng"
        st.write(
            f"Mẫu thu hẹp chỉ giữ tổ hợp {criteria} có ít nhất 10 vụ ở từng điều kiện. "
            "So sánh hai mẫu giúp đánh giá mức độ phụ thuộc của kết quả vào các nhóm ít dữ liệu."
        )
        sensitive = data.loc[data.metric.str.endswith("_pp")].copy()
        sensitive["Mẫu"] = sensitive["sample"].map(
            {"complete": "Đủ thông tin", "common_support": "Đủ 10 vụ mỗi bên"}
        )
        columns = ["Mẫu"]
        if lighting:
            sensitive["Khu vực"] = sensitive.area.map({v: k for k, v in areas.items()})
            columns.append("Khu vực")
        sensitive = sensitive.rename(
            columns={
                "n": "Số vụ",
                "value": "Chênh lệch",
                "lower": "Cận dưới 95%",
                "upper": "Cận trên 95%",
            }
        )
        st.caption("Chênh lệch và hai cận khoảng tin cậy tính bằng điểm phần trăm.")
        result_table(
            number_table(
                sensitive[columns + ["Số vụ", "Chênh lệch", "Cận dưới 95%", "Cận trên 95%"]],
                integers=["Số vụ"],
            ),
            rq.lower() + "_do_nhay",
        )


def prediction():
    metrics = load_aggregate("research_rq3_metrics")
    ranking = load_aggregate("research_rq3_shap")
    split = load_aggregate("research_rq3_splits").query("split=='test'").iloc[0]
    labels = {
        "training_mean": "Trung bình tập huấn luyện",
        "fractional_logit": "Logit phân số",
        "xgboost": "XGBoost",
    }
    section = st.radio(
        "Nội dung", ["Đánh giá mô hình", "Ưu tiên rà soát", "Tình huống giả định"], horizontal=True
    )
    context("Nội dung", section)
    if section == "Tình huống giả định":
        scenario()
        return
    if section == "Ưu tiên rà soát":
        capacity(split)
        return
    st.subheader("Khả năng xếp hạng trên tập kiểm tra", anchor=False)
    st.caption(
        "Huấn luyện trên dữ liệu 2021–2023. Dữ liệu năm 2024 dùng để chọn số cây, ngưỡng phân loại và hiệu chuẩn. Bảng dưới trình bày kết quả trước hiệu chuẩn."
    )
    model = metrics.loc[metrics.model.eq("xgboost")].iloc[0]
    st.write(
        f"XGBoost đạt AP **{vn(model.adjusted_ap, 3)}** trên {fmt_int(split.n)} vụ kiểm tra năm 2025. "
        f"KSI dự đoán bình quân là {vn(100 * model.prediction_mean)}%, "
        f"so với {vn(100 * model.adjusted_ksi_mean)}% quan sát."
    )
    table = metrics.assign(model=metrics.model.map(labels)).rename(
        columns={
            "model": "Mô hình",
            "adjusted_ap": "AP",
            "adjusted_f1": "F1",
            "log_loss": "Log-loss",
        }
    )
    result_table(number_table(table[["Mô hình", "AP", "F1", "Log-loss"]], digits=3), "du_doan")
    st.caption(
        "AP càng cao, mô hình càng xếp các vụ có KSI cao lên đầu danh sách. F1 kết hợp độ chính xác và độ bao phủ ở ngưỡng đã chọn. Log-loss càng thấp, dự đoán càng sát mục tiêu theo hàm mất mát này."
    )
    st.subheader("Yếu tố nào đóng góp nhiều nhất vào dự đoán?", anchor=False)
    count = st.slider("Số biến hiển thị", 5, len(ranking), 10)
    ranked = ranking.nlargest(count, "mean_abs_shap").sort_values("mean_abs_shap")
    fig = px.bar(
        ranked.assign(feature=ranked.feature.map(FEATURE_NAMES)),
        x="mean_abs_shap",
        y="feature",
        orientation="h",
        labels={"feature": "Biến", "mean_abs_shap": "SHAP tuyệt đối trung bình (log-odds)"},
        color_discrete_sequence=[KSI_COLOR],
    )
    st.plotly_chart(fig.update_layout(separators=",."), width="stretch")
    st.caption(
        "TreeSHAP trên mẫu 5.000 vụ năm 2025. Thanh càng dài, đóng góp trung bình xét theo độ lớn càng cao. Biểu đồ này không cho biết chiều tăng hay giảm trong một vụ cụ thể."
    )
    with st.expander("Bảng xếp hạng mức đóng góp"):
        display = ranked.iloc[::-1].copy()
        display["Biến"] = display.feature.map(FEATURE_NAMES)
        display = display.rename(columns={"mean_abs_shap": "SHAP tuyệt đối trung bình (log-odds)"})
        result_table(
            number_table(display[["Biến", "SHAP tuyệt đối trung bình (log-odds)"]], digits=4),
            "shap_chung",
        )
    st.write(
        "Dùng kết quả để rà soát các nhóm vụ đã ghi nhận mà mô hình xếp mức KSI cao, "
        "sau đó kiểm tra đặc điểm nào đóng góp vào dự đoán. Mô hình giả định thông tin hiện trường "
        "và phương tiện đã có. Hiệu quả trong điều phối cấp cứu chưa được đánh giá."
    )
    reading_note(
        "AP (Average Precision) đo khả năng xếp hạng các vụ theo mức độ nghiêm trọng. Giá trị SHAP tuyệt đối trung bình cho biết mức đóng góp của từng biến vào dự đoán. Biến đứng đầu chưa chắc là nguyên nhân gây thương tích nặng."
    )
    calibration()
