"""Smoke tests: every Streamlit page renders without exceptions (default and extreme filters)."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP_DIR = Path(__file__).resolve().parents[1] / "app"
AGG_FILE = APP_DIR.parent / "data" / "processed" / "agg" / "overview_monthly.parquet"

pytestmark = pytest.mark.skipif(not AGG_FILE.exists(), reason="run python -m src.etl.aggregate")


def run_page(page: str) -> AppTest:
    at = AppTest.from_file(str(APP_DIR / "Home.py"), default_timeout=30)
    at.run()
    if page != "home":
        at.switch_page(f"views/{page}.py").run()
    assert not at.exception, at.exception
    return at


def test_home_renders():
    at = run_page("home")
    assert at.title[0].value.startswith("Mức độ nghiêm trọng")


def test_overview_default_filters():
    at = run_page("overview")
    assert at.metric[0].value == "513.801"
    assert len(at.get("plotly_chart")) == 1


def test_overview_empty_filter_shows_warning():
    at = run_page("overview")
    at.sidebar.multiselect[1].set_value([]).run()
    assert not at.exception and len(at.warning) == 1


def test_overview_single_country_and_switch_metric():
    at = run_page("overview")
    at.sidebar.multiselect[1].set_value(["Wales"]).run()
    at.radio[0].set_value("Số vụ").run()
    assert not at.exception


@pytest.mark.parametrize("page", ["map","time","factors","casualties","speed","lighting"])
def test_added_dashboard_pages(page):
    at = run_page(page)
    assert len(at.get("plotly_chart")) == 1


@pytest.mark.parametrize("page", ["map","time","factors","casualties"])
def test_added_dashboard_empty_filter(page):
    at = run_page(page)
    at.sidebar.multiselect[0].set_value([]).run()
    assert not at.exception and len(at.warning) == 1


def test_analysis_index():
    at = run_page("results")
    assert len(at.get("page_link")) == 4


def test_comparison_filters():
    at = run_page("speed")
    at.selectbox[0].select_index(1).run()
    assert not at.exception
    assert any("−1,81" in m.value for m in at.markdown)
    at = run_page("lighting")
    at.selectbox[1].select("Nông thôn").run()
    assert not at.exception
    assert any("−3,76" in m.value for m in at.markdown)


def test_prediction_calibration():
    at = run_page("prediction")
    assert len(at.get("plotly_chart")) == 2
    assert any("26,10%" in m.value and "26,79%" in m.value for m in at.markdown)


def test_policy_checks():
    at = run_page("policy")
    assert at.metric[0].value == "94,28"
    assert at.metric[1].value == "98,80"
    assert any("−2,89" in m.value for m in at.markdown)
    for label, expected in [("Nhóm đối chứng", "+0,79"), ("KSI gốc và KSI điều chỉnh", "6,21")]:
        widget = next(w for w in at.selectbox if w.label == "Phân tích độ nhạy và độ tin cậy")
        widget.select(label).run()
        assert not at.exception
        assert any(expected in m.value for m in at.markdown)


def test_casualty_modes_match_eda():
    at = run_page("casualties")
    at.selectbox[0].select("Hình thức tham gia giao thông").run()
    table = at.dataframe[0].value.set_index("Nhóm")
    assert table.loc["Người trên ô tô con", "Cỡ mẫu"] == 347393
    assert table.loc["Người đi bộ", "Cỡ mẫu"] == 94398
    assert table.loc["Người trên ô tô con", "Tỷ lệ KSI (%)"] == pytest.approx(15.60, abs=.005)
    at.selectbox[0].select("Phương tiện liên quan").run()
    assert at.dataframe[0].value["Cỡ mẫu"].max() == 428598


def test_exploration_order_and_missing():
    at = run_page("factors")
    assert list(at.dataframe[0].value["Nhóm"]) == [f"{i} mph" for i in range(20, 71, 10)]
    assert any("513.798" in c.value for c in at.caption)
    at.selectbox[0].select("Loại đường").run()
    assert at.dataframe[0].value["Cỡ mẫu"].sum() == 500741
    assert any("13.060" in c.value for c in at.caption)
    at = run_page("casualties")
    labels = at.dataframe[0].value["Nhóm"].tolist()
    assert labels[:3] == ["0–5 tuổi", "6–10 tuổi", "11–15 tuổi"]
    assert labels[-1] == "Trên 75 tuổi"


def test_geography_and_grid_labels():
    at = run_page("overview")
    at.sidebar.multiselect[1].set_value(["Wales"]).run()
    assert at.metric[0].value == "15.787"
    assert "cảnh sát" in at.sidebar.multiselect[1].label
    at = run_page("policy")
    assert any("ONS" in c.value for c in at.caption)
    at = run_page("map")
    assert list(at.dataframe[0].value.columns[:2]) == ["Cột lưới", "Hàng lưới"]


def test_small_groups_do_not_enter_casualty_ranking():
    at = run_page("casualties")
    at.sidebar.multiselect[0].set_value([2025])
    at.sidebar.multiselect[1].set_value(["Wales"])
    at.selectbox[0].select("Hình thức tham gia giao thông").run()
    table = at.dataframe[0].value
    assert table.iloc[0]["Nhóm"] == "Người đi xe máy trên 500 cc"
    assert table.loc[table["Cỡ mẫu"] < 30].iloc[:, 2:].isna().all().all()
    assert table["Tỷ lệ KSI (%)"].isna().is_monotonic_increasing


def test_shared_filters_and_reset():
    at = run_page("overview")
    at.sidebar.multiselect[0].set_value([2025])
    at.sidebar.multiselect[1].set_value(["Wales"]).run()
    assert at.metric[0].value == "3.003"
    for page in ["time", "map", "factors", "casualties"]:
        at.switch_page(f"views/{page}.py").run()
        assert not at.exception
        assert at.sidebar.multiselect[0].value == [2025]
        assert at.sidebar.multiselect[1].value == ["Wales"]
    at.switch_page("views/speed.py").run()
    assert not at.sidebar.multiselect
    assert any("không áp dụng" in c.value for c in at.caption)
    at.switch_page("views/overview.py").run()
    assert at.metric[0].value == "3.003"
    at.sidebar.button[0].click().run()
    assert at.metric[0].value == "513.801"


def test_missing_years_and_policy_date():
    import json

    at = run_page("overview")
    at.sidebar.multiselect[1].set_value(["Wales"])
    at.sidebar.multiselect[0].set_value([2021, 2025]).run()
    chart = json.loads(at.get("plotly_chart")[0].proto.spec)
    assert chart["data"][0]["y"][12:48] == [None] * 36
    assert not chart["layout"].get("shapes")
    at.sidebar.multiselect[0].set_value([2023]).run()
    assert not at.exception
    assert json.loads(at.get("plotly_chart")[0].proto.spec)["layout"]["shapes"]


def test_comparison_within_area():
    at = run_page("factors")
    at.checkbox[0].check().run()
    next(w for w in at.selectbox if w.label == "Phân nhóm thêm theo").select("Khu vực").run()
    next(w for w in at.selectbox if w.label == "Khu vực").select("Thành thị").run()
    assert not at.exception
    assert at.dataframe[1].value["Cỡ mẫu"].tolist() == [84007, 227810]
    assert any("−3,21 điểm phần trăm" in m.value for m in at.markdown)
    at.sidebar.multiselect[1].set_value(["Wales"]).run()
    assert at.dataframe[1].value["Cỡ mẫu"].sum() < 15787


def test_small_cell_coverage():
    at = run_page("time")
    at.sidebar.multiselect[0].set_value([2025])
    at.sidebar.multiselect[1].set_value(["Wales"]).run()
    assert any("137/168" in c.value and "1.875" in c.value for c in at.caption)
    at.switch_page("views/map.py").run()
    assert any("45/76" in c.value and "534" in c.value for c in at.caption)


def test_comparison_people_and_small_groups():
    at = run_page("casualties")
    at.sidebar.selectbox[0].select("Vai trò trong vụ")
    at.checkbox[0].check().run()
    next(w for w in at.selectbox if w.label == "Phân nhóm thêm theo").select("Giới tính").run()
    next(w for w in at.selectbox if w.label == "Giới tính").select("Nữ").run()
    assert at.dataframe[1].value["Cỡ mẫu"].tolist() == [133533, 72391]
    at.sidebar.multiselect[0].set_value([2025])
    at.sidebar.multiselect[1].set_value(["Wales"])
    at.sidebar.selectbox[0].select("Hình thức tham gia giao thông").run()
    assert not at.exception
    assert at.dataframe[1].value["Tỷ lệ KSI điều chỉnh (%)"].isna().any()
    assert any("Chưa đủ dữ liệu" in info.value for info in at.info)


def test_home_has_guide_and_source():
    at = run_page("home")
    assert "Hướng dẫn sử dụng" in [element.label for element in at.expander]
    assert any("gov.uk" in c.value for c in at.caption)


@pytest.mark.parametrize("page", ["overview", "map", "time", "factors", "casualties",
                                  "speed", "lighting", "prediction", "policy"])
def test_shared_page_context_and_exports(page):
    at = run_page(page)
    assert "Cách đọc kết quả" in [element.label for element in at.expander]
    assert len(at.dataframe) > 0
    assert len(at.get("download_button")) == len(at.dataframe) + 1
    assert at.sidebar.get("download_button")[0].label == "Tải các bảng Excel"
    assert any("scope-line" in element.proto.body for element in at.get("html"))


def test_quarterly_and_annual_scope():
    at = run_page("overview")
    at.sidebar.multiselect[0].set_value([2025])
    at.sidebar.multiselect[1].set_value(["Wales"])
    at.radio[1].set_value("Quý").run()
    table = at.dataframe[0].value
    assert table["Số vụ"].tolist() == [678, 788, 780, 757]
    assert table["Tỷ lệ KSI điều chỉnh (%)"].iloc[0] == pytest.approx(39.5747, abs=.001)
    at.radio[0].set_value("Số vụ").run()
    at.checkbox[0].check().run()
    assert at.dataframe[0].value.iloc[1,-1] == pytest.approx(100*788/678)
    at.radio[1].set_value("Năm").run()
    assert at.dataframe[0].value["Số vụ KSI gốc"].tolist() == [1061]
    assert at.dataframe[0].value["Số vụ"].tolist() == [3003]


def test_weekend_hours_and_light():
    at = run_page("time")
    at.sidebar.multiselect[0].set_value([2025])
    at.sidebar.multiselect[1].set_value(["Wales"])
    at.selectbox[0].select("Cuối tuần")
    at.slider[0].set_value((7,9))
    at.radio[0].set_value("Theo giờ").run()
    assert at.dataframe[0].value["Số vụ"].sum() == 56
    assert at.dataframe[0].value["Giờ"].tolist() == [7,8,9]
    at.selectbox[1].select("Ban ngày")
    at.radio[0].set_value("Theo thứ").run()
    assert at.dataframe[0].value["Số vụ"].sum() == 54
    at.selectbox[1].select("Trời tối").run()
    assert at.dataframe[0].value["Số vụ"].sum() == 2
    assert at.dataframe[0].value["Tỷ lệ KSI (%)"].isna().all()


def test_map_district_and_coverage():
    at = run_page("map")
    assert at.dataframe[0].value["Số vụ"].sum() == 513748
    assert any("53 vụ thiếu" in c.value for c in at.caption)
    district = next(w for w in at.multiselect if "ONS" in w.label)
    district.set_value(["Birmingham (E08000025)"]).run()
    assert at.dataframe[0].value["Số vụ"].sum() == 11322
    at.radio[1].set_value("Bản đồ nền").run()
    assert not at.exception
    assert len(at.get("plotly_chart")) == 1
    at.radio[0].set_value("Tỷ lệ KSI (%)").run()
    assert not at.exception
    assert at.dataframe[0].value["Số vụ"].sum() == 11322


def test_ksi_modes_and_reference_population():
    import json

    at = run_page("factors")
    at.radio[0].set_value("KSI gốc").run()
    fig = json.loads(at.get("plotly_chart")[0].proto.spec)
    assert fig["layout"]["shapes"][0]["x0"] == pytest.approx(100 * 124366 / 513801)
    assert at.dataframe[0].value.iloc[0,2] == pytest.approx(19.65356,abs=.0001)
    at.radio[0].set_value("Đối chiếu hai cách tính").run()
    pair = at.dataframe[0].value.iloc[0]
    assert pair["Cỡ mẫu"] == 88096
    assert pair["Tỷ lệ KSI điều chỉnh (%)"] == pytest.approx(20.42191,abs=.0001)
    assert pair.iloc[-1] == pytest.approx(0.76835,abs=.0001)


def test_cross_counts_and_reverse_fields():
    at = run_page("factors")
    at.checkbox[1].check().run()
    at.radio[1].set_value("Cỡ mẫu").run()
    assert at.dataframe[1].value.iloc[0]["Thành thị"] == 84007
    assert at.dataframe[2].value["Cỡ mẫu"].sum() == 513740
    at.sidebar.selectbox[0].select("Khu vực").run()
    at.radio[1].set_value("Cỡ mẫu").run()
    t = at.dataframe[1].value.set_index("Khu vực")
    assert t.loc["Thành thị","20 mph"] == 84007
    assert t.loc["Nông thôn","30 mph"] == 39488


def test_severity_by_role():
    at = run_page("casualties")
    at.sidebar.selectbox[0].select("Vai trò trong vụ")
    at.radio[0].set_value("Cơ cấu thương tích gốc").run()
    assert not at.exception
    table = at.dataframe[0].value.set_index("Nhóm")
    assert table["Cỡ mẫu"].sum() == 652821
    assert table["Tử vong"].sum() == 8033
    row = table.loc["Người đi bộ"]
    assert row["Cỡ mẫu"] == 94398
    assert row["Bị thương nặng"] == 27168
    assert row["Tử vong (%)"] == pytest.approx(100*1924/94398)


def test_new_variables_by_age_and_vehicle():
    at = run_page("factors")
    at.sidebar.selectbox[0].select("Tuổi người điều khiển trẻ nhất").run()
    table = at.dataframe[0].value
    assert table["Cỡ mẫu"].sum() == 486161
    assert table.iloc[-1]["Cỡ mẫu"] == 10643
    at.sidebar.selectbox[0].select("Xe máy trong vụ").run()
    assert at.dataframe[0].value.set_index("Nhóm").loc["Có ghi nhận","Cỡ mẫu"] == 85042
    at.sidebar.selectbox[0].select("Người đi xe máy thương vong").run()
    assert at.dataframe[0].value.set_index("Nhóm").loc["Có ghi nhận","Cỡ mẫu"] == 78854


def test_model_contrasts_and_support():
    at = run_page("speed")
    table = at.dataframe[0].value
    assert table["Số vụ"].tolist() == [355421,329933,329933]
    assert table.iloc[:, -1].tolist() == pytest.approx([-3.18372,-1.95081,-1.79248],abs=.0001)
    at = run_page("lighting")
    at.selectbox[0].select_index(1).run()
    assert any("−1,04" in m.value for m in at.markdown)
    assert any("0,086" in m.value for m in at.markdown)
    detail = at.dataframe[1].value
    assert detail["Số vụ quan sát"].tolist() == [15987, 38768]
    assert detail["Số vụ quan sát"].sum() == at.dataframe[0].value.iloc[-1]["Số vụ"]
    assert detail["KSI sau chuẩn hóa (%)"].diff().iloc[-1] == pytest.approx(-1.04, abs=.005)
    assert len(at.dataframe[2].value) == 6


def test_review_priority():
    at = run_page("prediction")
    at.radio[0].set_value("Ưu tiên rà soát").run()
    assert not at.exception
    assert {m.value for m in at.metric} == {"10.153","52,75%","19,69%","1,97 lần"}
    at.slider[0].set_value(100).run()
    assert {m.value for m in at.metric} == {"101.525","26,79%","100,00%","1,00 lần"}


def test_scenario_prediction_and_validation():
    at = run_page("prediction")
    at.radio[0].set_value("Tình huống giả định").run()
    assert not at.exception
    assert len(at.dataframe[0].value)==22
    initial = at.metric[1].value
    at.number_input[0].set_value(1).run()
    assert at.warning and not at.metric
    at.number_input[0].set_value(3).run()
    assert not at.exception and at.metric[1].value != initial


def test_policy_tabs_and_scopes():
    at = run_page("policy")
    assert [tab.label for tab in at.tabs] == [
        "Kết quả DiD", "Trước chính sách", "Sau chính sách", "Độ nhạy", "Sơ đồ nhân quả"
    ]
    for i in range(3):
        for j in range(3):
            at.selectbox[0].select_index(i)
            at.selectbox[1].select(["n_ksi_adj", "n_collisions", "ksi_rate_adj"][j]).run()
            assert not at.exception
            summary, monthly, slopes, periods = [t.value for t in at.dataframe][:4]
            assert len(monthly) == 32 and len(slopes) == 3 and len(periods) == 5
            assert monthly["Tháng"].iloc[-1] == "08/2023"
            assert periods["Giai đoạn"].iloc[0] == "10/2023 – 03/2024"
            assert periods["Giai đoạn"].iloc[-1] == "10/2025 – 12/2025"
            diff = summary.iloc[j]["Chênh lệch"]
            assert slopes.iloc[0]["DiD sau chính sách"] == pytest.approx(diff)
            assert periods["Chênh lệch"].dot([6, 6, 6, 6, 3]) / 27 == pytest.approx(diff)
            assert at.metric[0].value.endswith("%") == (j == 2)


def test_policy_periods_match_research():
    import numpy as np
    import pandas as pd

    from src.etl.web_aggregates import policy_periods

    panel = pd.read_parquet(AGG_FILE.parent / "research_rq4_monthly.parquet")
    periods = policy_periods(panel)
    source = APP_DIR.parent / "reports/causal/robustness/checks.csv"
    cols = ["expected", "did", "low", "high"]
    baseline = periods.query("metric == 'n_ksi_adj' and scope == 'all_roads'")
    if source.exists():
        np.testing.assert_allclose(baseline[cols], pd.read_csv(source).query("test == 'event'")[cols])
    assert len(periods) == 45
    assert periods.n_pre.eq(32).all()
    assert periods.n_post.sum() == 27 * 9
    rate = periods.loc[periods.metric.eq("ksi_rate_adj")]
    np.testing.assert_allclose(rate.expected, rate.w_pre + rate.e_post - rate.e_pre)
    counts = periods.loc[~periods.metric.eq("ksi_rate_adj")]
    np.testing.assert_allclose(counts.expected, counts.w_pre * counts.e_post / counts.e_pre)
    with pytest.raises(ValueError, match="Incomplete"):
        policy_periods(panel.iloc[1:])


def test_excel_preserves_filters_and_hidden_values():
    from io import BytesIO

    import pandas as pd
    from openpyxl import load_workbook

    run_page("overview")
    from components.exports import workbook

    frame = pd.DataFrame({"Nhóm": ["Nhóm A", "Nhóm B"], "KSI (%)": [24.212345, None]})
    data = workbook([("Phạm vi", "Wales · 2025")], [("filtered", frame)])
    book = load_workbook(BytesIO(data))
    assert book.sheetnames == ["Thông tin", "Bảng 1"]
    assert book["Thông tin"]["B3"].value == "Wales · 2025"
    assert book["Bảng 1"]["B2"].value == pytest.approx(24.212345)
    assert book["Bảng 1"]["B3"].value is None


def test_web_archive(tmp_path):
    from zipfile import ZipFile

    from src.package_web import TABLES, build

    output = tmp_path / "web.zip"
    build(output)
    with ZipFile(output) as archive:
        assert archive.testzip() is None
        names = set(archive.namelist())
        assert {"app/Home.py", "docs/causal/dag.png", "requirements.txt", "app/components/exports.py"} <= names
        assert {n for n in names if n.startswith("data/")} == {
            f"data/processed/agg/{key}.parquet" for key in TABLES
        }
        assert all(not n.startswith(("reports/", ".venv/", ".git/")) for n in names)
        assert not any("secrets" in n or n.endswith(".env") for n in names)
        assert b"openpyxl==" in archive.read("requirements.txt")
