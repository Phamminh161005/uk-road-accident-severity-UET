"""Filters and chart helpers shared by the exploration pages."""

import pandas as pd
import streamlit as st

from components.style import (
    COUNTRY_HELP,
    COUNTRY_LABEL,
    COUNTRY_ORDER,
    fmt_int,
)
from src.analysis.exploration import DRIVER_AGES, VEHICLE_COUNTS
from src.analysis.metrics import MIN_KSI, MIN_N

LEVELS = {
    "Motorway": "Đường cao tốc",
    "A(M)": "Đường A(M)",
    "A": "Đường A",
    "B": "Đường B",
    "C": "Đường C",
    "Unclassified": "Đường chưa phân hạng",
    "Not at junction or within 20 metres": "Cách giao lộ trên 20 m",
    "Using private drive or entrance": "Lối ra vào đường tư nhân",
    "Other junction": "Giao lộ khác",
    "T or staggered junction": "Giao lộ chữ T hoặc so le",
    "Crossroads": "Ngã tư",
    "Junction with more than four arms (not roundabout)": "Giao lộ trên bốn nhánh, trừ vòng xuyến",
    "Give way or uncontrolled": "Nhường đường hoặc không có điều khiển",
    "Stop sign": "Biển dừng",
    "Authorised person": "Người được phép điều khiển giao thông",
    "Auto traffic signal": "Đèn tín hiệu tự động",
    "Flood over 3cm. deep": "Ngập sâu trên 3 cm",
    "Wet or damp": "Ướt hoặc ẩm",
    "Dry": "Khô",
    "Snow": "Có tuyết",
    "Frost or ice": "Sương giá hoặc băng",
    "True": "Có ghi nhận",
    "False": "Không ghi nhận",
    "Male": "Nam",
    "Female": "Nữ",
    "(missing)": "Thiếu thông tin",
    "Urban": "Thành thị",
    "Rural": "Nông thôn",
    "Daylight": "Ban ngày",
    "Darkness - lights lit": "Trời tối, đèn đang sáng",
    "Darkness - lights unlit": "Trời tối, đèn tắt",
    "Darkness - no lighting": "Trời tối, không có đèn",
    "Darkness - lighting unknown": "Trời tối, chưa rõ chiếu sáng",
    "Single carriageway": "Đường có một phần xe chạy",
    "Dual carriageway": "Đường có phần xe chạy tách riêng",
    "One way street": "Đường một chiều",
    "Roundabout": "Vòng xuyến",
    "Slip road": "Đường nhánh lên xuống",
    "Driver or rider": "Người điều khiển",
    "Passenger": "Hành khách",
    "car": "Ô tô",
    "motorcycle": "Xe máy",
    "pedal_cycle": "Xe đạp",
    "pedestrian": "Người đi bộ",
    "Fatal": "Tử vong",
    "Serious": "Nghiêm trọng",
    "Slight": "Nhẹ",
    "Fine no high winds": "Trời quang, không gió mạnh",
    "Raining no high winds": "Mưa, không gió mạnh",
    "Snowing no high winds": "Tuyết, không gió mạnh",
    "Fine + high winds": "Trời quang, gió mạnh",
    "Raining + high winds": "Mưa, gió mạnh",
    "Snowing + high winds": "Tuyết, gió mạnh",
    "Fog or mist": "Sương mù",
    "Other": "Khác",
    "Motorcycle over 500cc rider or passenger": "Người đi xe máy trên 500 cc",
    "Motorcycle - unknown cc rider or passenger": "Người đi xe máy chưa rõ dung tích",
    "Electric motorcycle rider or passenger": "Người đi xe máy điện",
    "Motorcycle over 125cc and up to 500cc rider or  passenger": "Người đi xe máy trên 125 đến 500 cc",
    "Agricultural vehicle occupant": "Người trên xe nông nghiệp",
    "Other vehicle occupant": "Người trên phương tiện khác",
    "Horse rider": "Người cưỡi ngựa",
    "Personal powered transporter rider (incl. e-scooter)": "Người dùng xe cá nhân có động cơ",
    "Pedestrian": "Người đi bộ",
    "Mobility scooter rider": "Người dùng xe hỗ trợ di chuyển",
    "Motorcycle 50cc and under rider or passenger": "Người đi xe máy đến 50 cc",
    "Cyclist": "Người đi xe đạp",
    "Motorcycle 125cc and under rider or passenger": "Người đi xe máy đến 125 cc",
    "Goods vehicle (7.5 tonnes mgw and over) occupant": "Người trên xe tải từ 7,5 tấn",
    "Goods vehicle (unknown weight) occupant": "Người trên xe tải chưa rõ khối lượng",
    "Goods vehicle (over 3.5t. and under 7.5t.) occupant": "Người trên xe tải (trên 3,5 đến dưới 7,5 tấn)",
    "Minibus (8 - 16 passenger seats) occupant": "Người trên xe khách 8–16 chỗ",
    "Van / Goods vehicle (3.5 tonnes mgw or under) occupant": "Người trên xe van hoặc xe tải đến 3,5 tấn",
    "Car occupant": "Người trên ô tô con",
    "Bus or coach occupant (17 or more pass seats)": "Người trên xe buýt, xe khách từ 17 chỗ",
    "Tram occupant": "Người trên tàu điện mặt đất",
    "Taxi/Private hire car occupant": "Người trên taxi hoặc xe thuê có tài xế",
    "bus_coach": "Xe buýt, xe khách từ 17 chỗ",
    "light_goods": "Xe van, xe tải đến 3,5 tấn",
    "heavy_goods": "Xe tải trên 3,5 tấn",
    "other": "Phương tiện khác",
    "unknown": "Chưa rõ loại phương tiện",
}


def reset_scope(years, countries):
    st.session_state["scope"] = years, countries
    st.session_state["scope_revision"] = st.session_state.get("scope_revision", 0) + 1


def scope_controls(df, key):
    """Render on exploration pages. Keep a separate copy across non-exploration pages."""
    years = sorted(df.collision_year.unique().tolist())
    countries = [c for c in COUNTRY_ORDER if c in set(df.country)]
    key += str(st.session_state.get("scope_revision", 0))
    saved_years, saved_countries = st.session_state.get("scope", (years, countries))
    with st.sidebar:
        st.header("Bộ lọc chung")
        chosen_years = st.multiselect(
            "Năm", years, default=[y for y in years if y in saved_years], key=key + "_years"
        )
        chosen_countries = st.multiselect(
            COUNTRY_LABEL,
            countries,
            default=[c for c in countries if c in saved_countries],
            key=key + "_countries",
            help=COUNTRY_HELP,
        )
        st.button(
            "Đặt lại năm và quốc gia",
            on_click=reset_scope,
            args=(years, countries),
            width="stretch",
        )
        st.caption("Áp dụng cho Tổng quan và các trang Khám phá dữ liệu.")
    st.session_state["scope"] = sorted(chosen_years), list(chosen_countries)


def filter_period(df, key):
    scope_controls(df, key)
    return select_period(df)


def select_period(df):
    years, countries = st.session_state["scope"]
    subset = df.loc[df.collision_year.isin(years) & df.country.isin(countries)]
    label = ", ".join(map(str, years))
    if len(years) > 1 and years[-1] - years[0] + 1 == len(years):
        label = f"{years[0]}–{years[-1]}"
    return subset, label, ", ".join(countries)


def check_rows(frame):
    if frame.empty or frame.n.sum() == 0:
        st.warning("Không có dữ liệu cho bộ lọc đã chọn.")
        st.stop()


def eligible_groups(frame):
    return (frame.n >= MIN_N) & (frame.ksi_adj >= MIN_KSI)


def label_groups(grouped, factor):
    if factor == "age_band_of_casualty":
        grouped = grouped.sort_values(
            "level", key=lambda s: s.str.extract(r"(\d+)", expand=False).astype(int)
        )
        grouped["Nhóm"] = (
            grouped.level.str.replace(" - ", "–").replace("Over 75", "Trên 75") + " tuổi"
        )
    elif factor in ("min_driver_age_band", "vehicles_band"):
        order = DRIVER_AGES if factor == "min_driver_age_band" else VEHICLE_COUNTS
        grouped = grouped.sort_values("level", key=lambda s: s.map(order.index))
        grouped["Nhóm"] = grouped.level + (" tuổi" if factor == "min_driver_age_band" else "")
    elif factor == "speed_limit":
        grouped = grouped.sort_values("level", key=pd.to_numeric)
        grouped["Nhóm"] = grouped.level.map(lambda x: f"{float(x):g} mph")
    else:
        grouped["Nhóm"] = grouped.level.map(LEVELS)
        if grouped["Nhóm"].isna().any():
            raise ValueError(f"Thiếu nhãn tiếng Việt cho {factor}")
    return grouped


def coverage(frame, unit, noun):
    hidden = frame.loc[~eligible_groups(frame)]
    if not hidden.empty:
        st.caption(
            f"Không hiển thị tỷ lệ KSI cho {fmt_int(len(hidden))}/{fmt_int(len(frame))} {noun} "
            f"với tổng cộng {fmt_int(hidden.n.sum())} {unit}. Mỗi {noun} này có dưới {MIN_N} {unit} "
            f"hoặc dưới {MIN_KSI} trường hợp KSI ước tính."
        )
