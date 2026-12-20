"""Supplementary evidence for the research dashboard."""
import plotly.graph_objects as go
import streamlit as st

from components.data import load_aggregate
from components.presentation import result_table
from components.style import KSI_COLOR, fmt_int, number_table


def vn(value, digits=2, show_sign=False):
    sign = "+" if show_sign else ""
    return format(value, f"{sign}.{digits}f").replace(".", ",").replace("-", "−")


def calibration():
    data = load_aggregate("research_rq3_recalibration").set_index("model")
    base, corrected = data.loc["original"], data.loc["recalibrated"]
    table = data.reset_index()
    table["Phiên bản"] = table.model.map({"original": "Gốc", "recalibrated": "Sau hiệu chuẩn"})
    table["Dự đoán bình quân (%)"] = 100 * table.prediction_mean
    table["Quan sát (%)"] = 100 * table.adjusted_ksi_mean
    table = table.rename(columns={"mean_gap_pp": "Sai lệch (điểm %)",
                                  "log_loss": "Log-loss", "adjusted_ap": "AP"})
    st.subheader("Điểm dự đoán có sát số liệu quan sát?")
    st.write(f"Trên cùng {fmt_int(corrected.n)} vụ năm 2025, dự đoán bình quân tăng "
             f"từ **{vn(100 * base.prediction_mean)}% lên {vn(100 * corrected.prediction_mean)}%** "
             f"sau hiệu chuẩn. Mức quan sát là **{vn(100 * corrected.adjusted_ksi_mean)}%**. AP giữ nguyên.")
    bins = load_aggregate("research_rq3_calibration_bins")
    limit = 100 * bins[["original", "recalibrated", "observed"]].max().max() + 2
    chart = go.Figure()
    chart.add_scatter(x=[0, limit], y=[0, limit], mode="lines", name="Dự đoán bằng quan sát",
                      line={"color": "#777", "dash": "dot"}, hoverinfo="skip")
    for key, title, color in [("original", "Gốc", "#0072B2"),
                              ("recalibrated", "Sau hiệu chuẩn", KSI_COLOR)]:
        chart.add_scatter(x=100*bins[key], y=100*bins.observed, mode="lines+markers",
                          name=title, line={"color": color}, customdata=bins.n,
                          hovertemplate="Dự đoán %{x:.2f}%<br>Quan sát %{y:.2f}%<br>%{customdata} vụ<extra></extra>")
    chart.update_layout(xaxis={"title": "KSI dự đoán bình quân (%)", "range": [0, limit]},
                        yaxis={"title": "KSI điều chỉnh quan sát (%)", "range": [0, limit]})
    st.plotly_chart(chart.update_layout(separators=",."), width="stretch")
    result_table(number_table(table[["Phiên bản", "Dự đoán bình quân (%)", "Quan sát (%)",
                         "Sai lệch (điểm %)", "Log-loss", "AP"]], digits=4), "hieu_chuan")
    st.caption("Hai đường dùng cùng các nhóm vụ, chia theo điểm dự đoán gốc. Hệ số hiệu chuẩn khớp trên năm 2024. "
               "Năm 2025 đã dùng trong đánh giá ban đầu, nên đây là đánh giá bổ sung.")


def policy_checks():
    st.subheader("Kết quả thay đổi thế nào khi đổi cách phân tích?")
    st.caption("Các kiểm tra dưới đây dùng phạm vi toàn Wales. Chọn phương án để đọc kết quả và giới hạn.")
    option = st.selectbox("Phân tích độ nhạy và độ tin cậy",
                          ["Mùa vụ và tự tương quan", "Nhóm đối chứng", "KSI gốc và KSI điều chỉnh"])
    if option == "Mùa vụ và tự tương quan":
        season = load_aggregate("research_rq4_seasonality").set_index("model")
        original, monthly = season.loc["original"], season.loc["month_of_year"]
        st.write(f"Khi xét tháng trong năm, chênh lệch thu hẹp từ **{vn(original.estimate)} "
                 f"còn {vn(monthly.estimate)} vụ/tháng**. Khoảng tin cậy 95% xấp xỉ của mô hình có xét mùa vụ "
                 f"là từ {vn(monthly.low)} đến {vn(monthly.high)} vụ/tháng và bao gồm 0.")
        acf = load_aggregate("research_rq4_residual_acf")
        chart = go.Figure()
        for key, label, color in [("original", "Mô hình gốc", "#0072B2"),
                                  ("month_of_year", "Có xét tháng trong năm", KSI_COLOR)]:
            part = acf.loc[acf.model.eq(key)]
            chart.add_bar(x=part.lag, y=part.correlation, name=label, marker_color=color,
                          customdata=part.pairs,
                          hovertemplate="Độ trễ %{x} tháng<br>Tương quan %{y:.2f}<br>%{customdata} cặp<extra></extra>")
        chart.update_layout(barmode="group", xaxis={"title": "Độ trễ (tháng)", "dtick": 1},
                            yaxis_title="Tương quan phần dư")
        st.plotly_chart(chart.update_layout(separators=",."), width="stretch")
        st.caption("Tương quan phần dư tính giữa các cặp cách đúng số tháng trên trục. "
                   "Khoảng tin cậy dùng sai số chuẩn Newey–West.")
    elif option == "Nhóm đối chứng":
        data = load_aggregate("research_rq4_local_control").query("scope == 'all_wales'")
        base = data.loc[data.control.eq("england")].iloc[0]
        local = data.loc[data.control.eq("synthetic")].iloc[0]
        st.write(f"Đổi từ England toàn quốc sang đối chứng địa phương tổng hợp làm chênh lệch đổi "
                 f"từ **{vn(base.difference)} sang {vn(local.difference, show_sign=True)} vụ/tháng**.")
        display = data.assign(control=data.control.map(
            {"england": "England toàn quốc", "synthetic": "Địa phương tổng hợp"})).rename(columns={
                "control": "Đối chứng", "validation_rmse": "Sai số trước chính sách (RMSE)",
                "difference": "Chênh lệch sau chính sách (vụ/tháng)"})
        result_table(number_table(display[["Đối chứng", "Sai số trước chính sách (RMSE)",
                              "Chênh lệch sau chính sách (vụ/tháng)"]], digits=2), "doi_chung")
        st.caption("Quy đổi cả hai đối chứng bằng dữ liệu 2021–2022, sau đó kiểm tra độ khớp trên 01–08/2023. "
                   "Mốc quy đổi ngắn hơn mốc 32 tháng trong kết quả chính nên ước lượng theo England cũng thay đổi. Phương án đối chứng tổng hợp chưa có khoảng tin cậy riêng cho việc ước lượng trọng số.")
    else:
        data = load_aggregate("research_rq4_measurement")
        display = data.loc[data.outcome.isin(["raw", "adjusted"])].copy()
        display["outcome"] = display.outcome.map({"raw": "KSI gốc", "adjusted": "KSI điều chỉnh"})
        display = display.rename(columns={"outcome": "Cách đo", "wales_change": "Thay đổi ở Wales",
                                          "expected_change": "Thay đổi dự kiến", "did": "Chênh lệch DiD"})
        result_table(number_table(display[["Cách đo", "Thay đổi ở Wales", "Thay đổi dự kiến", "Chênh lệch DiD"]], digits=2), "cach_do")
        st.caption("Đơn vị của các cột số là vụ/tháng.")
        bridge = data.set_index("outcome").loc["adjusted_minus_raw"]
        st.write(f"Ở Wales, chênh lệch giữa hai cách đo thu hẹp từ {vn(bridge.wales_pre)} còn "
                 f"{vn(bridge.wales_post)} vụ/tháng. Vì vậy, mức tăng của KSI điều chỉnh nhỏ hơn "
                 f"mức tăng của KSI gốc {vn(-bridge.wales_change)} vụ/tháng. Sau khi tính cả thay đổi "
                 f"dự kiến theo England, hai ước lượng DiD lệch nhau {vn(abs(bridge.did))} vụ/tháng.")
        forces = load_aggregate("research_rq4_force_change")
        row = forces.loc[forces.place.eq("Wales") & forces.police_force.eq("Dyfed-Powys")].iloc[0]
        st.write(f"Riêng các vụ do Dyfed-Powys ghi nhận, phần chênh giữa KSI điều chỉnh và KSI gốc "
                 f"giảm từ **{vn(row.pre)} xuống {vn(row.post)} vụ/tháng**. Đây là chênh lệch giữa hai cách đo.")
