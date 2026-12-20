"""Descriptive rates, comparisons and two-way tables for STATS19."""

from textwrap import wrap

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.data import load_aggregate
from components.explorer import check_rows, label_groups, select_period
from components.exports import context
from components.presentation import reading_note, result_table
from components.style import KSI_COLOR, fmt_int, fmt_pct, number_table
from src.analysis.metrics import MIN_KSI, MIN_N, wilson_ci

ADJ = "KSI điều chỉnh"
RAW = "KSI gốc"
BOTH = "Đối chiếu hai cách tính"
INJURY = "Cơ cấu thương tích gốc"
FIELDS = {RAW: "ksi_raw", ADJ: "ksi_adj"}
COLORS = {ADJ: KSI_COLOR, RAW: "#106a72"}
ORDERED = {"speed_limit", "vehicles_band", "age_band_of_casualty", "min_driver_age_band"}
COUNTS = ["n", "ksi_adj", "ksi_raw"]


def allowed(frame, mode):
    result = frame.n.ge(MIN_N)
    for name, field in FIELDS.items():
        if mode in (name, BOTH):
            result &= frame[field].ge(MIN_KSI)
    return result


def pair_rows(dataset, field, second):
    data, _, _ = select_period(load_aggregate(dataset + "_pairs"))
    direct = data.loc[data.factor.eq(field) & data.second.eq(second)]
    if direct.empty:
        direct = data.loc[data.factor.eq(second) & data.second.eq(field)].rename(
            columns={"level": "value", "value": "level"}
        )
    return direct.groupby(["level", "value"], observed=True)[COUNTS].sum().reset_index()


def complete(frame, unit, two=False):
    valid = ~frame[["level", "value"] if two else ["level"]].eq("(missing)").any(axis=1)
    missing = frame.loc[~valid, "n"].sum()
    if missing:
        reason = "ít nhất một trong hai đặc điểm" if two else "đặc điểm đang xét"
        st.caption(
            f"Loại {fmt_int(missing)} {unit} thiếu thông tin về {reason} khỏi phép so sánh này."
        )
    return frame.loc[valid].copy()


def rates(frame, mode):
    out = frame[["Nhóm", "n"]].rename(columns={"n": "Cỡ mẫu"})
    ok = allowed(frame, mode)
    for name, field in FIELDS.items():
        if mode in (name, BOTH):
            out[f"Tỷ lệ {name} (%)"] = (100 * frame[field] / frame.n).where(ok)
    if mode == BOTH:
        out["Điều chỉnh − gốc (điểm phần trăm)"] = out[f"Tỷ lệ {ADJ} (%)"] - out[f"Tỷ lệ {RAW} (%)"]
    return out


def chart_style(fig, labels, title, multi=False):
    wide = any(len(label) > 22 for label in labels)
    fig.update_layout(
        separators=",.",
        paper_bgcolor="white",
        plot_bgcolor="white",
        height=max(320, 110 + len(labels) * (60 if wide or multi else 39)),
        margin={"l": 10, "r": 15, "t": 55 if multi else 20, "b": 20},
        legend={"orientation": "h", "y": 1.01, "yanchor": "bottom"},
        xaxis={"title": title, "rangemode": "tozero", "gridcolor": "#e3ebee"},
        yaxis={
            "autorange": "reversed",
            "automargin": True,
            "tickmode": "array",
            "tickvals": labels,
            "ticktext": ["<br>".join(wrap(label, width=20)) for label in labels],
        },
    )
    st.plotly_chart(fig, width="stretch")


def factor_view(frame, field, primary, mode, unit, years, regions):
    base = frame[COUNTS].sum()
    grouped = complete(frame.groupby("level", observed=True)[COUNTS].sum().reset_index(), unit)
    if grouped.empty:
        st.warning("Không có bản ghi đủ thông tin để phân nhóm.")
        return
    grouped = label_groups(grouped, field)
    focus = RAW if mode == RAW else ADJ
    eligible = allowed(grouped, mode)
    grouped["rate"] = (100 * grouped[FIELDS[focus]] / grouped.n).where(eligible)
    if field not in ORDERED:
        grouped = grouped.sort_values(["rate", "Nhóm"], ascending=[False, True])
    shown = grouped.dropna(subset=["rate"])
    multi = mode == BOTH
    table = rates(grouped, mode)
    if not multi:
        if mode == ADJ:
            table = table.rename(columns={f"Tỷ lệ {mode} (%)": "Tỷ lệ KSI (%)"})
        lo, hi = wilson_ci(shown[FIELDS[mode]], shown.n)
        table.loc[shown.index, "Cận dưới 95%"] = 100 * lo
        table.loc[shown.index, "Cận trên 95%"] = 100 * hi
    if shown.empty:
        st.info("Không có nhóm đủ điều kiện hiển thị tỷ lệ. Hãy mở rộng bộ lọc.")
    else:
        fig = go.Figure()
        for name, col in FIELDS.items():
            if not multi and name != mode:
                continue
            values = 100 * shown[col] / shown.n
            err = (
                None
                if multi
                else {
                    "type": "data",
                    "symmetric": False,
                    "array": 100 * hi - values,
                    "arrayminus": values - 100 * lo,
                    "thickness": 1.3,
                }
            )
            fig.add_bar(
                name=name,
                x=values,
                y=shown["Nhóm"],
                orientation="h",
                customdata=shown.n,
                marker_color=COLORS[name],
                error_x=err,
                hovertemplate="%{y}<br>"
                + name
                + ": %{x:.2f}%<br>Cỡ mẫu: %{customdata:,.0f}<extra></extra>",
            )
        fig.update_layout(barmode="group", showlegend=multi)
        if not multi and base.n >= MIN_N and base[FIELDS[mode]] >= MIN_KSI:
            reference = 100 * base[FIELDS[mode]] / base.n
            fig.add_vline(x=reference, line_dash="dot", line_width=2, line_color="#143c55")
            st.caption(
                f"Đường dọc nét đứt là tỷ lệ {mode} chung của {fmt_int(base.n)} {unit} theo bộ lọc năm và quốc gia ({fmt_pct(reference / 100, 2)}), trước khi loại bản ghi thiếu đặc điểm."
            )
        chart_style(
            fig, shown["Nhóm"].tolist(), "Tỷ lệ KSI (%)" if multi else f"Tỷ lệ {mode} (%)", multi
        )
        if multi:
            diff = 100 * (shown.ksi_adj - shown.ksi_raw) / shown.n
            i = diff.abs().idxmax()
            st.write(
                f"Chênh lệch tuyệt đối lớn nhất giữa hai cách tính thuộc nhóm **{shown.loc[i, 'Nhóm']}** "
                f"({fmt_pct(shown.loc[i, 'ksi_raw'] / shown.loc[i, 'n'], 2)} theo KSI gốc và "
                f"{fmt_pct(shown.loc[i, 'ksi_adj'] / shown.loc[i, 'n'], 2)} sau điều chỉnh)."
            )
        elif len(shown) > 1:
            top = shown.loc[shown.rate.idxmax()]
            st.write(
                f"Nhóm **{top['Nhóm']}** có tỷ lệ {mode} cao nhất trong các nhóm hiển thị "
                f"({fmt_pct(top.rate / 100, 2)} trên {fmt_int(top.n)} {unit})."
            )
    st.caption(
        f"STATS19 {years} · {regions} · {primary} · {mode} · N = {fmt_int(shown.n.sum())} {unit} trong các nhóm hiển thị tỷ lệ."
    )
    if len(shown) < len(grouped):
        st.info(
            f"Có {len(grouped) - len(shown)} nhóm chỉ hiển thị cỡ mẫu do không đạt ngưỡng công bố tỷ lệ."
        )
    result_table(
        number_table(table, integers=["Cỡ mẫu"]), f"{field}_{'both' if multi else FIELDS[mode]}"
    )


def choose_groups(rows, field, second, other, mode, unit):
    if second:
        levels = label_groups(pd.DataFrame({"level": rows.value.unique()}), second)
        chosen = st.selectbox(other, levels["Nhóm"].tolist())
        context("Điều kiện so sánh A và B", f"{other} · {chosen}")
        code = levels.loc[levels["Nhóm"].eq(chosen), "level"].iloc[0]
        rows = rows.loc[rows.value.eq(code)]
    groups = label_groups(rows.groupby("level", observed=True)[COUNTS].sum().reset_index(), field)
    labels = groups["Nhóm"].tolist()
    if len(labels) < 2:
        st.info("Chỉ có một nhóm trong phạm vi đã chọn. Hãy mở rộng bộ lọc.")
        return
    left, right = st.columns(2)
    a = left.selectbox("Nhóm A", labels)
    b = right.selectbox("Nhóm B", [label for label in labels if label != a])
    pair = groups.set_index("Nhóm").loc[[a, b]].reset_index()
    result_table(number_table(rates(pair, mode), integers=["Cỡ mẫu"]), "so_sanh_" + field)
    if not allowed(pair, mode).all():
        st.info("Chưa đủ dữ liệu để tính chênh lệch giữa hai nhóm.")
        return
    for name, col in FIELDS.items():
        if mode in [name, BOTH]:
            values = 100 * pair[col] / pair.n
            diff = f"{values.iloc[0] - values.iloc[1]:+.2f}".replace(".", ",").replace("-", "−")
            st.write(f"Chênh lệch tỷ lệ {name} (A − B) là **{diff} điểm phần trăm**.")
    st.caption(
        f"So sánh mô tả trên {fmt_int(pair.n.sum())} {unit} của hai nhóm. Các đặc điểm khác vẫn có thể khác nhau."
    )


def cross_view(dataset, factors, primary, unit, mode):
    field = factors[primary]
    other = st.selectbox("Đặc điểm theo cột", [f for f in factors if f != primary])
    context("Cột của bảng chéo", other)
    second = factors[other]
    rows = complete(pair_rows(dataset, field, second), unit, two=True)
    if rows.empty:
        st.info("Không có bản ghi đủ thông tin về cả hai đặc điểm.")
        return
    axes = []
    for key, factor in [("level", field), ("value", second)]:
        levels = label_groups(pd.DataFrame({"level": rows[key].unique()}), factor)
        rows[key] = rows[key].map(levels.set_index("level")["Nhóm"])
        axes.append(levels["Nhóm"].tolist())
    measures = [name for name in FIELDS if mode in (name, BOTH)]
    measure = st.radio("Nội dung từng ô", [*measures, "Cỡ mẫu"], horizontal=True)
    context("Nội dung bảng chéo", measure)
    rows["score"] = (
        rows.n
        if measure == "Cỡ mẫu"
        else (100 * rows[FIELDS[measure]] / rows.n).where(allowed(rows, mode))
    )
    grid = rows.pivot(index="level", columns="value", values="score").reindex(
        index=axes[0], columns=axes[1]
    )
    st.write(f"**{primary} × {other}** · {fmt_int(rows.n.sum())} {unit} có đủ hai đặc điểm.")
    st.caption(
        "Mỗi ô dùng số bản ghi thuộc đồng thời nhóm ở hàng và nhóm ở cột. "
        "Ô trống ở chế độ cỡ mẫu là tổ hợp không có bản ghi. Khi xem tỷ lệ, các ô dưới ngưỡng cũng được để trống."
    )
    if measure != "Cỡ mẫu":
        st.caption(f"Đơn vị của các ô là % · {measure}.")
    grid = grid.rename_axis(index=primary, columns=None).reset_index()
    result_table(
        number_table(grid, digits=0 if measure == "Cỡ mẫu" else 2),
        f"bang_cheo_{field}_{second}_{FIELDS.get(measure, 'n')}",
    )

    with st.expander("Cỡ mẫu và tỷ lệ theo từng tổ hợp"):
        detail = rates(rows.rename(columns={"level": "Nhóm"}), mode).rename(
            columns={"Nhóm": primary}
        )
        detail.insert(1, other, rows.value)
        result_table(number_table(detail, integers=["Cỡ mẫu"]), f"chi_tiet_{field}_{second}")


def severity_view(dataset, field):
    rows = complete(pair_rows(dataset, field, "casualty_severity"), "người", two=True)
    if rows.empty:
        st.info("Không có dữ liệu trong phạm vi này.")
        return
    # Each row denominator covers all three observed severity levels, even absent levels.
    levels = {"Fatal": "Tử vong", "Serious": "Bị thương nặng", "Slight": "Bị thương nhẹ"}
    groups = (
        rows.pivot(index="level", columns="value", values="n")
        .reindex(columns=list(levels))
        .fillna(0)
        .astype(int)
        .reset_index()
    )
    groups = label_groups(groups, field)
    groups["Cỡ mẫu"] = groups[list(levels)].sum(axis=1)
    mask = (groups["Cỡ mẫu"] >= MIN_N) & ((groups.Fatal + groups.Serious) >= MIN_KSI)
    table = groups[["Nhóm", "Cỡ mẫu"]].copy()
    fig = go.Figure()
    for (code, name), color in zip(levels.items(), ["#763425", "#df7122", "#198478"], strict=True):
        col = f"{name} (%)"
        table[name] = groups[code]
        table[col] = (100 * groups[code] / groups["Cỡ mẫu"]).where(mask)
        fig.add_bar(
            y=table.loc[mask, "Nhóm"],
            x=table.loc[mask, col],
            orientation="h",
            name=name,
            marker_color=color,
            customdata=table.loc[mask, name],
            hovertemplate="%{y}<br>"
            + name
            + ": %{customdata:,.0f} người (%{x:.2f}%)<extra></extra>",
        )
    fig.update_layout(barmode="stack")
    st.caption(
        f"Mỗi thanh biểu thị 100% số người thương vong trong nhóm. Mức thương tích theo ghi nhận ban đầu. "
        f"Có {fmt_int(table.loc[mask, 'Cỡ mẫu'].sum())} người trong các nhóm hiển thị."
    )
    if mask.any():
        chart_style(fig, table.loc[mask, "Nhóm"].tolist(), "Tỷ lệ trong nhóm (%)", True)
    else:
        st.info("Không có nhóm đủ điều kiện hiển thị tỷ lệ.")
    result_table(number_table(table, integers=["Cỡ mẫu", *levels.values()]), "thuong_tich_" + field)
    reading_note(
        "Các nhóm không đủ 30 người hoặc có dưới 5 người tử vong hay bị thương nặng chỉ hiển thị số người. Cơ cấu này sử dụng mức thương tích gốc của từng người."
    )


def explore(data, dataset, factors, primary, unit, years, regions):
    field = factors[primary]
    frame = data.loc[data.factor.eq(field)]
    check_rows(frame)
    modes = [ADJ, RAW, BOTH] + ([INJURY] if dataset == "casualty" else [])
    st.subheader(primary, anchor=False)
    mode = st.radio("Chỉ số", modes, horizontal=True, key=dataset + "_mode")
    context("Đặc điểm và chỉ số", f"{primary} · {mode}")
    if mode == BOTH:
        st.caption(
            "Hai tỷ lệ dùng cùng mẫu số trong mỗi nhóm. Cột chênh lệch lấy tỷ lệ KSI điều chỉnh trừ tỷ lệ KSI gốc."
        )
    if mode == INJURY:
        severity_view(dataset, field)
        return
    with st.container(key=f"main_{dataset}"):
        factor_view(frame, field, primary, mode, unit, years, regions)
    with st.container(horizontal=True):
        compare = st.checkbox("So sánh hai nhóm", key="compare_" + dataset)
        cross = st.checkbox("Xem bảng chéo", key="cross_" + dataset)
    if compare:
        st.subheader("So sánh hai nhóm")
        other = st.selectbox(
            "Phân nhóm thêm theo", ["Không phân nhóm thêm"] + [f for f in factors if f != primary]
        )
        second = factors.get(other)
        rows = pair_rows(dataset, field, second) if second else frame
        rows = complete(rows, unit, two=bool(second))
        if not rows.empty:
            choose_groups(rows, field, second, other, mode, unit)
        else:
            st.info("Không có dữ liệu đủ thông tin để so sánh.")
    if cross:
        st.subheader("Bảng chéo theo hai đặc điểm")
        cross_view(dataset, factors, primary, unit, mode)
    reading_note(
        f"Tỷ lệ dùng số {unit} trong từng nhóm làm mẫu số. KSI gốc dùng mức thương tích được ghi nhận ban đầu. "
        "KSI điều chỉnh dùng giá trị 1 cho trường hợp tử vong và xác suất bị thương nặng do DfT cung cấp cho các trường hợp còn lại. "
        "Thanh sai số thể hiện khoảng tin cậy Wilson 95% xấp xỉ khi xem riêng từng chỉ số. "
        f"Ẩn tỷ lệ khi nhóm có dưới {MIN_N} {unit} hoặc dưới {MIN_KSI} trường hợp KSI theo cách tính đang chọn. "
        "Khi đối chiếu, cả hai cách tính đều phải đạt ngưỡng. Chênh lệch tính bằng điểm phần trăm."
    )
