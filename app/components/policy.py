"""Policy estimates and diagnostics for Wales."""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.data import load_aggregate
from components.exports import context
from components.presentation import result_table
from components.research_checks import policy_checks, vn
from components.style import KSI_COLOR, number_table

SCOPES = {
    "Toàn bộ đường": "all_roads",
    "Loại các vụ do Dyfed-Powys ghi nhận": "without_dyfed_powys",
    "Đường đô thị ghi nhận 20 hoặc 30 mph": "urban_20_30",
}
RATE = "ksi_rate_adj"
LABELS = {
    "n_ksi_adj": "Số vụ KSI điều chỉnh",
    "n_collisions": "Số vụ có người thương vong",
    RATE: "Tỷ lệ KSI điều chỉnh",
}
WINDOWS = {
    "full": "01/2021 – 08/2023",
    "from_2022": "01/2022 – 08/2023",
    "before_crash": "01/2021 – 04/2023",
}


def plot(fig, unit):
    fig.update_layout(
        separators=",.",
        height=345,
        paper_bgcolor="white",
        plot_bgcolor="white",
        margin={"l": 8, "r": 12, "b": 12, "t": 68},
        legend={"orientation": "h", "y": 1.02, "yanchor": "bottom"},
        yaxis={"title": unit, "gridcolor": "#e1eaef", "automargin": True},
        xaxis={"automargin": True},
    )
    st.plotly_chart(fig, width="stretch")


def summary_table(frame, title, name):
    table = frame.rename(
        columns={
            "w_post": "Wales sau chính sách",
            "expected": "Mức dự kiến",
            "did": "Chênh lệch",
            "low": "Cận dưới 95%",
            "high": "Cận trên 95%",
        }
    )
    result_table(
        number_table(
            table[
                [
                    title,
                    "Wales sau chính sách",
                    "Mức dự kiến",
                    "Chênh lệch",
                    "Cận dưới 95%",
                    "Cận trên 95%",
                ]
            ],
            digits=2,
        ),
        name,
    )


def calculation(r, rate):
    st.subheader("Mức dự kiến tại Wales được tính thế nào?", anchor=False)
    st.write(
        "Phương pháp sai biệt kép (Difference-in-Differences, DiD) dùng thay đổi ở England để ước tính mức Wales có thể đạt nếu giữ chính sách cũ."
    )
    if rate:
        st.write(
            "Với tỷ lệ, DiD lấy mức thay đổi ở Wales trừ mức thay đổi ở England. Mỗi tháng có trọng số như nhau."
        )
        st.write(
            f"Mức dự kiến = {vn(r.w_pre)}% + ({vn(r.e_post)}% − {vn(r.e_pre)}%) ≈ **{vn(r.expected)}%**."
        )
    else:
        st.write(
            "Với số vụ, hai nơi có quy mô rất khác nhau. Thay vì cộng trực tiếp số vụ tăng hoặc giảm ở England vào mức ban đầu của Wales, phân tích giả định hai nơi có cùng mức thay đổi tương đối nếu không có chính sách."
        )
        st.write(
            f"Hệ số quy đổi = số vụ bình quân trước chính sách ở Wales chia cho mức ở England = {vn(r.w_pre)} ÷ {vn(r.e_pre)} ≈ **{vn(r.scale, 6)}**."
        )
        st.write(
            f"Mức dự kiến = hệ số quy đổi × số vụ bình quân sau chính sách ở England = {vn(r.scale, 6)} × {vn(r.e_post)} ≈ **{vn(r.expected)} vụ/tháng**."
        )
    st.caption(
        "Chênh lệch bằng mức quan sát tại Wales trừ mức dự kiến. Phép tính sử dụng số liệu chưa làm tròn."
    )


def results(frame, r, rate, unit, key):
    a, b, c = st.columns(3)
    a.metric("Wales sau chính sách", vn(r.w_post) + ("%" if rate else ""))
    b.metric("Dự kiến theo England", vn(r.expected) + ("%" if rate else ""))
    c.metric("Chênh lệch DiD", vn(r.did, show_sign=True))
    st.write(
        f"Khoảng tin cậy 95% xấp xỉ của chênh lệch từ **{vn(r.low)} đến {vn(r.high)} {unit}**."
    )
    if r.low <= 0 <= r.high:
        st.info(
            "Khoảng tin cậy bao gồm 0. Chưa xác định rõ mức quan sát cao hay thấp hơn mức dự kiến."
        )
    else:
        st.info(
            f"Mức quan sát {'thấp' if r.did < 0 else 'cao'} hơn mức dự kiến. Việc quy chênh lệch này cho chính sách còn phụ thuộc vào giả định về xu hướng và lựa chọn đối chứng."
        )
    if r.scope == "all_roads" and r.metric == "n_ksi_adj":
        st.write(
            "Khi dùng nhóm đối chứng tổng hợp từ các địa phương ở England, chênh lệch đổi dấu. "
            "Kết quả hiện chưa đủ để kết luận chính sách làm giảm số vụ KSI trên toàn Wales. "
            "Xem thẻ Độ nhạy để đối chiếu hai cách chọn nhóm so sánh."
        )
    calculation(r, rate)
    st.subheader("Số vụ và tỷ lệ KSI thay đổi ra sao?", anchor=False)
    names = {**LABELS, "n_ksi_raw": "Số vụ KSI gốc"}
    table = frame.assign(**{"Chỉ số": frame.metric.map(names)})
    summary_table(table, "Chỉ số", key + "_tong_hop")
    st.caption(
        "Số vụ tính bình quân mỗi tháng. Tỷ lệ tính bằng %, chênh lệch và hai cận của dòng tỷ lệ tính bằng điểm phần trăm. Khoảng tin cậy dùng sai số chuẩn Newey–West với độ trễ 3 tháng."
    )
    indexed = frame.set_index("metric")
    ksi, total = indexed.loc["n_ksi_adj"], indexed.loc["n_collisions"]
    st.write(
        f"So với mức dự kiến riêng của từng chỉ số, tổng số vụ có người thương vong thấp hơn **{vn(-100 * total.did / total.expected)}%**, còn số vụ KSI điều chỉnh thấp hơn **{vn(-100 * ksi.did / ksi.expected)}%**. "
        "Khi mẫu số giảm mạnh hơn tử số, tỷ lệ KSI có thể tăng dù số vụ KSI thấp hơn dự kiến."
    )
    st.caption(
        "Tỷ lệ trong bảng là trung bình các tỷ lệ từng tháng. Mức dự kiến của tỷ lệ được ước tính riêng, nên không thể tính lại bằng cách chia hai số vụ dự kiến trong bảng."
    )


def before(scope, metric, estimates, r, rate, key):
    st.subheader("Trước chính sách, hai địa bàn có diễn biến tương tự nhau?", anchor=False)
    st.write(
        "Giả định xu hướng song song đòi hỏi Wales và England sẽ thay đổi tương tự nếu Wales giữ chính sách cũ. Kiểm tra dữ liệu trước chính sách giúp đánh giá tính hợp lý của giả định này."
    )
    panel = load_aggregate("research_rq4_monthly")
    pair = (
        panel.loc[panel.scope.eq(scope) & panel.event_time.lt(0)]
        .pivot(index="month", columns="country", values=metric)
        .sort_index()
    )
    ref = "England" if rate else "England quy đổi"
    table = pd.DataFrame(
        {
            "Tháng": pd.to_datetime(pair.index).strftime("%m/%Y"),
            "Wales": pair.Wales,
            ref: pair.England * r.scale,
        }
    )
    table["Chênh lệch"] = table.Wales - table[ref]
    fig = go.Figure()
    for col, color, dash in [("Wales", "#087769", "solid"), (ref, KSI_COLOR, "dash")]:
        fig.add_scatter(
            x=table.index,
            y=table[col],
            name=col,
            mode="lines+markers",
            line={"color": color, "dash": dash},
            hovertemplate="%{x|%m/%Y} · %{y:.2f}<extra>" + col + "</extra>",
        )
    plot(fig, "Tỷ lệ KSI điều chỉnh (%)" if rate else "Vụ/tháng")
    st.caption(
        "So sánh mức thay đổi của tỷ lệ theo tháng, không yêu cầu hai tỷ lệ bằng nhau."
        if rate
        else "Số vụ của England được nhân với hệ số quy đổi của toàn bộ 32 tháng trước chính sách."
    )
    with st.expander("Số liệu theo tháng"):
        result_table(number_table(table.reset_index(drop=True)), key + "_thang")
    diag = load_aggregate("research_rq4_pre")
    d = diag.loc[diag.scope.eq(scope) & diag.metric.eq(metric)].merge(
        estimates, on="window", validate="one_to_one", suffixes=("", "_did")
    )
    d["Giai đoạn trước"] = d.window.map(WINDOWS)
    st.subheader("Kết quả có phụ thuộc vào giai đoạn so sánh?", anchor=False)
    st.write(
        "Độ dốc đo mức thay đổi trung bình mỗi tháng của chênh lệch giữa hai địa bàn theo đường hồi quy tuyến tính. Giá trị dương cho thấy chênh lệch tăng theo thời gian."
    )
    show = d.rename(
        columns={
            "slope": "Độ dốc",
            "lo95": "Cận dưới 95%",
            "hi95": "Cận trên 95%",
            "did": "DiD sau chính sách",
        }
    )
    result_table(
        number_table(
            show[
                ["Giai đoạn trước", "Độ dốc", "Cận dưới 95%", "Cận trên 95%", "DiD sau chính sách"]
            ],
            digits=3,
        ),
        key + "_xu_huong",
    )
    st.caption(
        "Hai cận áp dụng cho độ dốc. "
        + (
            "Độ dốc tính bằng điểm phần trăm mỗi tháng, DiD bằng điểm phần trăm."
            if rate
            else "Độ dốc cho biết số vụ bình quân tháng thay đổi bao nhiêu sau mỗi tháng. DiD tính bằng vụ/tháng. Mỗi giai đoạn có hệ số quy đổi riêng."
        )
    )
    hits = int(((d.lo95 > 0) | (d.hi95 < 0)).sum())
    st.write(
        f"Có {hits} trong {len(d)} giai đoạn có khoảng tin cậy 95% của độ dốc không chứa 0. "
        "Khi khoảng tin cậy chứa 0, dữ liệu chưa cho thấy rõ xu hướng tuyến tính của chênh lệch. Điều này chưa đủ để xác nhận giả định xu hướng song song."
    )


def after(scope, metric, rate, unit, key):
    d = load_aggregate("research_rq4_periods")
    d = d.loc[d.scope.eq(scope) & d.metric.eq(metric)].copy()

    def month(offset):
        return (pd.Period("2023-09", freq="M") + int(offset)).strftime("%m/%Y")

    d["Giai đoạn"] = [month(a) + " – " + month(b) for a, b in zip(d.start, d.stop, strict=True)]
    st.subheader("Chênh lệch thay đổi thế nào sau chính sách?", anchor=False)
    st.write(
        "Mỗi giai đoạn dùng cùng 32 tháng trước chính sách làm mốc. "
        + (
            "Mức dự kiến bằng tỷ lệ bình quân trước chính sách tại Wales cộng với mức thay đổi của tỷ lệ tại England trong giai đoạn tương ứng."
            if rate
            else "Mức dự kiến bằng số vụ bình quân tại England trong chính giai đoạn đó nhân với hệ số quy đổi trước chính sách."
        )
    )
    fig = go.Figure(
        go.Scatter(
            x=d["Giai đoạn"],
            y=d.did,
            mode="markers",
            marker={"size": 11, "color": "#087769"},
            error_y={
                "type": "data",
                "symmetric": False,
                "array": d.high - d.did,
                "arrayminus": d.did - d.low,
            },
            customdata=d[["low", "high"]].to_numpy(),
            hovertemplate="%{x}<br>Chênh lệch %{y:.2f}<br>KTC 95% [%{customdata[0]:.2f}, %{customdata[1]:.2f}]<extra></extra>",
        )
    )
    fig.add_hline(y=0, line_dash="dot", line_color="#445c70")
    fig.update_xaxes(tickangle=-30)
    plot(fig, unit.capitalize())
    st.caption(
        "Điểm dưới đường 0 biểu thị mức quan sát thấp hơn dự kiến. Thanh dọc là khoảng tin cậy 95% xấp xỉ. Giai đoạn cuối chỉ gồm ba tháng, nên cần thận trọng khi so sánh với các giai đoạn sáu tháng."
    )
    summary_table(d, "Giai đoạn", key + "_sau")


def diagram():
    st.subheader("Chính sách có thể ảnh hưởng đến số vụ KSI qua những cơ chế nào?", anchor=False)
    st.write(
        "Đồ thị có hướng không chu trình (DAG) mô tả các giả định của nghiên cứu. Mũi tên biểu diễn chiều tác động giả định."
    )
    dag = Path(__file__).resolve().parents[2] / "docs/causal/dag.png"
    if dag.is_file():
        st.image(str(dag), width="stretch")
    else:
        st.warning("Thiếu tệp docs/causal/dag.png. Các kết quả định lượng vẫn có thể xem ở các thẻ khác.")
    st.caption(
        "Ô cam là chính sách. Ô xanh lá là số vụ KSI ước tính sau điều chỉnh. Viền nét đứt biểu thị số vụ KSI thực tế, không quan sát được trực tiếp."
    )
    st.write(
        "**Địa bàn và thời gian.** Wales áp dụng chính sách từ ngày 17/9/2023. Địa bàn và tháng cũng có thể liên quan đến lưu lượng, mức độ nghiêm trọng và cách cảnh sát ghi nhận thương tích."
    )
    st.write(
        "**Cơ chế trung gian.** Thay đổi giới hạn tốc độ có thể làm thay đổi tốc độ di chuyển hoặc lựa chọn tuyến. Khi ước lượng tác động tổng thể, việc cố định các biến này có thể loại bỏ một phần tác động cần đo."
    )
    st.write(
        "**Giới hạn.** Sơ đồ rút gọn tập trung vào hai cơ chế trên. Dữ liệu chưa tách được ảnh hưởng của thay đổi giám sát hay hành vi lái xe. Phạm vi toàn Wales cũng bao gồm các tuyến không đổi giới hạn tốc độ."
    )


def policy():
    left, right = st.columns(2)
    scope = SCOPES[left.selectbox("Phạm vi phân tích", list(SCOPES))]
    metric = right.selectbox("Chỉ số", list(LABELS), format_func=LABELS.get)
    rate = metric == RATE
    unit = "điểm phần trăm" if rate else "vụ/tháng"
    data = load_aggregate("research_rq4")
    sample = data.loc[data.scope.eq(scope)]
    estimates = sample.loc[sample.metric.eq(metric)]
    frame = sample.loc[sample.window.eq("full")]
    r = frame.loc[frame.metric.eq(metric)].iloc[0]
    key = f"wales_{scope}_{metric}"
    context("Phạm vi chính", next(k for k,v in SCOPES.items() if v==scope))
    context("Chỉ số chính", LABELS[metric])
    context("Kỳ so sánh", "01/2021 – 08/2023 và 10/2023 – 12/2025, loại tháng 9/2023")
    context("Đơn vị DiD", "Số vụ tính bằng vụ/tháng. Chênh lệch tỷ lệ tính bằng điểm phần trăm. Các kiểm tra bổ sung dùng toàn Wales.")
    st.caption(
        "01/2021 – 08/2023 · 32 tháng trước  |  09/2023 · tháng chuyển tiếp, loại khỏi phép tính  |  10/2023 – 12/2025 · 27 tháng sau"
    )
    if scope == "urban_20_30":
        st.warning(
            "Giới hạn tốc độ được ghi tại thời điểm xảy ra vụ tai nạn. Nhóm này có thể thay đổi sau chính sách và chưa xác định chính xác các tuyến chuyển từ 30 xuống 20 mph."
        )
    elif scope == "without_dyfed_powys":
        st.caption(
            "Loại các vụ do Dyfed-Powys ghi nhận để kiểm tra độ nhạy với thay đổi cách phân loại thương tích năm 2023. Phạm vi địa lý cũng thay đổi theo."
        )
    tabs = st.tabs(
        ["Kết quả DiD", "Trước chính sách", "Sau chính sách", "Độ nhạy", "Sơ đồ nhân quả"]
    )
    with tabs[0]:
        st.caption(
            LABELS[metric]
            + (" (%) · Chênh lệch tính bằng điểm phần trăm" if rate else " (vụ/tháng)")
        )
        results(frame, r, rate, unit, key)
    with tabs[1]:
        before(scope, metric, estimates, r, rate, key)
    with tabs[2]:
        after(scope, metric, rate, unit, key)
    with tabs[3]:
        st.info(
            "Các kiểm tra bổ sung dùng số vụ KSI trên toàn Wales, độc lập với hai lựa chọn phía trên."
        )
        policy_checks()
    with tabs[4]:
        diagram()
