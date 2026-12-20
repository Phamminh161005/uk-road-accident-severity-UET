# Phân tích mức độ nghiêm trọng của tai nạn giao thông đường bộ

Ứng dụng Streamlit sử dụng STATS19 của [Bộ Giao thông Anh](https://www.gov.uk/government/statistical-data-sets/road-safety-open-data), giai đoạn 2021-2025 tại England, Wales và Scotland. Dữ liệu gồm các vụ có người thương vong được cảnh sát ghi nhận. Phần phân tích chuyên sâu gồm giới hạn tốc độ, chiếu sáng, dự đoán KSI bằng XGBoost và chính sách 20 mph tại Wales.

## Chạy ứng dụng từ mã nguồn

Dùng Python 3.12. Giải nén toàn bộ kho mã nguồn hoặc dùng Git để tải về. Mở PowerShell tại thư mục chứa `requirements.txt`. Các lệnh bên dưới dùng môi trường ảo để tránh ảnh hưởng đến các dự án khác.

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -m streamlit run app/Home.py --server.address=127.0.0.1
```

Mở [ứng dụng cục bộ](http://localhost:8501). Nhấn Ctrl+C để dừng. Với bộ lọc mặc định, trang Số liệu tổng quan hiển thị 513.801 vụ và tỷ lệ KSI điều chỉnh 25,29%. Kho mã nguồn có sẵn 29 tệp Parquet trong `data/processed/agg/`, bao gồm mô hình đã huấn luyện. Có thể dùng lưới ngoại tuyến trên trang Bản đồ.

## Kiểm thử và đóng gói

Chạy từ thư mục gốc sau khi cài đặt. Trên Windows, có thể dùng `.venv/Scripts/python.exe` thay cho `python` trong tất cả lệnh dưới đây. Trên Linux và macOS, dùng `.venv/bin/python`.

```powershell
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe -m src.package_web
```

Bản tải từ GitHub chạy 92 kiểm thử và bỏ qua một kiểm thử đối chiếu với dữ liệu từng vụ. Chạy lại sau bước tạo bảng phân tích để kiểm tra đủ 93 trường hợp. Gói `reports/web/STATS19_Streamlit.zip` có [hướng dẫn triển khai](docs/web_deploy.md), mã ứng dụng, dữ liệu tổng hợp và mô hình. Gói này không có bộ kiểm thử hay dữ liệu cấp vụ.

## Tái tạo kết quả từ dữ liệu gốc

Các lệnh sau chạy trong môi trường ảo đã kích hoạt, từ thư mục gốc. Nên dùng một bản sao riêng vì các lệnh ghi lại kết quả. Dữ liệu gốc và bảng từng vụ, từng người không được đưa lên GitHub.

### 1. Tải và kiểm tra đầu vào

```sh
python -m src.etl.download
```

DfT cập nhật các tệp `last-5-years` theo thời gian. Trước khi xử lý, đối chiếu các năm 2021-2025 và số dòng với bảng dưới. Nếu kỳ dữ liệu đã đổi, dùng đúng bản phát hành 2021-2025 của DfT và đặt các tệp theo tên trong `src/etl/download.py`. Lệnh tải giữ nguyên tệp đã có.

| Bảng | Số dòng |
| --- | ---: |
| Collisions | 513.801 |
| Vehicles | 937.265 |
| Casualties | 652.821 |

### 2. Giải mã, làm sạch, liên kết và đối chiếu

```sh
python -m src.etl.codebook
python -m src.etl.clean
python -m src.etl.build
python -m src.etl.ras_check
```

Kiểm tra `data/processed/build_report.json`, `ras_check.csv` và `ras_check_vehicles.csv`. Bảng `collision_analysis.parquet` có một dòng cho mỗi vụ. Bảng `casualty_analysis.parquet` có một dòng cho mỗi người thương vong.

### 3. Phân tích khám phá và mô hình

Mở `notebooks/01_eda.ipynb` trong Jupyter với môi trường đã cài và chạy các ô theo thứ tự. Để xuất HTML, lưu notebook đã chạy, tạo thư mục `reports/html` rồi chạy `python notebooks/export_eda.py`.

```sh
python -m src.causal.rq1_rq2_feasibility
python -m src.analysis.rq1_fractional_logit
python -m src.analysis.rq2_fractional_logit
python -m src.analysis.rq3_xgboost
python -m src.analysis.rq3_xgboost --calibration-only
```

Các tệp `reports/rq1/standardized_ksi.csv` và `reports/rq2/standardized_ksi.csv` chứa kết quả chuẩn hóa. Xem `reports/rq3/metrics.csv`, `shap_importance.csv` và `recalibration/comparison.csv` để đối chiếu hiệu năng, đóng góp của biến và hiệu chuẩn.

### 4. Đánh giá chính sách tại Wales

```sh
python -m src.causal.prepare_data
python -m src.causal.pretrends
python -m src.causal.did
python -m src.causal.check_did_regression
python -m src.causal.robustness
python -m src.causal.rq4_diagnostics
python -m src.causal.local_control
python -m src.causal.segment_feasibility
```

Kết quả chính nằm trong `reports/causal/did/estimates.csv`. Kiểm tra giả định và độ nhạy trong các thư mục `pretrends`, `diagnostics`, `robustness` và `local_control`. Bước kiểm tra đồ thị riêng `python -m src.causal.identification` sử dụng DoWhy 0.14 và NetworkX, cần môi trường tương thích riêng. Không cần DoWhy để chạy ước lượng DiD.

### 5. Cập nhật ứng dụng và kiểm tra

```sh
python -m src.etl.web_aggregates
python -m src.analysis.rq3_xgboost --web-only
python -m pytest -q
```

Lệnh đầu tạo 8 bảng mô tả và 19 bảng nghiên cứu. Lệnh thứ hai tái tạo mô hình, kiểm tra với kết quả RQ3, rồi ghi `scenario.parquet` và `review_capacity.parquet`. Sau đó có thể chạy lại ứng dụng hoặc đóng gói.

Các tiện ích xuất tài liệu cũ trong `src/analysis/export_final.py` và `src/causal/export_progress_2.py` dùng thêm python-docx và python-pptx. Chúng không thuộc quy trình tái tạo số liệu.
