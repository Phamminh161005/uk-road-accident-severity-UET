# STATS19 | Phân tích mức độ nghiêm trọng của tai nạn giao thông đường bộ

Đồ án học phần Dự án công nghệ tại Trường Đại học Công nghệ, Đại học Quốc gia Hà Nội.

Hệ thống giúp người phân tích an toàn giao thông nhận diện các nhóm tai nạn có hậu quả nghiêm trọng, ưu tiên hồ sơ cần rà soát và đánh giá chính sách giới hạn tốc độ 20 mph tại Wales.

Cảnh sát tại England, Wales và Scotland ghi nhận 513.801 vụ tai nạn đường bộ có người thương vong trong giai đoạn 2021–2025. Sau khi điều chỉnh để giảm ảnh hưởng của khác biệt trong cách ghi nhận thương tích, ước tính 25,29% số vụ có ít nhất một người tử vong hoặc bị thương nặng (KSI, *Killed or Seriously Injured*). Tỷ lệ này mô tả hậu quả của các vụ đã xảy ra. Dữ liệu không cho biết xác suất gặp tai nạn trên mỗi chuyến đi.

[Xem video demo hệ thống trên Google Drive](https://drive.google.com/file/d/1C1Sjaw9XpTXDde2gD51X83iKs4FOOEZq/view?usp=sharing)

[Chạy ứng dụng](#chay-web) · [Kết quả nghiên cứu](#ket-qua) · [Dùng thử](#dung-thu) · [Kiến trúc](#kien-truc) · [Tái tạo kết quả](#tai-tao)

![Trang Số liệu tổng quan hiển thị số vụ, số người thương vong và tỷ lệ KSI điều chỉnh theo tháng tại England, Wales và Scotland](docs/images/overview.png)

<a id="chay-web"></a>

## Chạy ứng dụng từ mã nguồn

Dùng Python 3.12. Giải nén toàn bộ kho mã nguồn hoặc dùng Git để tải về. Mở PowerShell tại thư mục chứa `requirements.txt`. Các lệnh bên dưới dùng môi trường ảo để tránh ảnh hưởng đến các dự án khác.

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -m streamlit run app/Home.py --server.address=127.0.0.1
```

Mở [ứng dụng cục bộ](http://127.0.0.1:8501), chọn Số liệu tổng quan và đối chiếu các chỉ số mặc định với ảnh trên. Nhấn Ctrl+C để dừng máy chủ. Kho mã nguồn đã có dữ liệu tổng hợp và mô hình đã huấn luyện, nên có thể chạy web ngay sau khi cài thư viện.

<a id="ket-qua"></a>

## Bốn câu hỏi nghiên cứu và kết quả chính

Hai câu hỏi đầu xem xét mối liên hệ giữa giới hạn tốc độ, điều kiện chiếu sáng và hậu quả tai nạn. Câu hỏi thứ ba đánh giá khả năng kết hợp nhiều đặc điểm để chọn hồ sơ cần rà soát trước. Câu hỏi cuối cùng xem xét sự thay đổi về số vụ KSI sau khi Wales hạ giới hạn mặc định từ 30 xuống 20 mph trên các tuyến thuộc diện áp dụng vào ngày 17/9/2023.

| Câu hỏi | Phương pháp | Kết quả |
|---|---|---|
| **RQ1.** Tỷ lệ KSI khác nhau thế nào giữa đường 20 và 30 mph? | Hồi quy logit phân số và chuẩn hóa trên 329.933 vụ đủ thông tin. | Tỷ lệ KSI điều chỉnh ở nhóm 20 mph là 22,32%, so với 24,11% ở nhóm 30 mph. [Chênh lệch](reports/rq1/standardized_ksi.csv) là −1,79 điểm phần trăm, khoảng tin cậy 95% từ −2,84 đến −0,75. |
| **RQ2.** Khi trời tối, tỷ lệ KSI có khác nhau giữa nơi đèn đường đang sáng và nơi không có đèn đường? | Chuẩn hóa trên 123.320 vụ và kiểm tra riêng thành thị, nông thôn. | Nơi đèn đang sáng có tỷ lệ thấp hơn 1,88 điểm phần trăm. Khi thu hẹp mẫu để hai nhóm dễ so sánh hơn, [chênh lệch](reports/rq2/standardized_ksi.csv) còn −1,04 điểm phần trăm và khoảng tin cậy 95% chứa 0. |
| **RQ3.** Mô hình giúp ưu tiên hồ sơ năm tiếp theo đến mức nào? | Huấn luyện XGBoost trên dữ liệu 2021–2023, hiệu chuẩn trên năm 2024 và kiểm tra trên năm 2025. | Trong [10.153 hồ sơ có điểm cao nhất](reports/rq3/recalibration/bins.csv), tỷ lệ KSI điều chỉnh đạt 52,75%, gần gấp đôi [mức chung 26,79%](reports/rq3/recalibration/comparison.csv). Theo [SHAP](reports/rq3/shap_importance.csv), số phương tiện và sự hiện diện của xe máy đóng góp nhiều nhất vào dự đoán. |
| **RQ4.** Sau khi Wales áp dụng chính sách 20 mph, số vụ KSI chênh lệch bao nhiêu so với dự kiến? | Sai biệt kép (DiD) trên toàn Wales, dùng mức thay đổi tương đối tại England làm đối chứng. | Trong 27 tháng sau chính sách, Wales có trung bình 94,28 vụ KSI điều chỉnh/tháng, so với 98,80 vụ dự kiến. [Chênh lệch](reports/causal/did/estimates.csv) là −4,52 vụ/tháng, khoảng tin cậy 95% từ −12,23 đến +3,19. |

### Cách diễn giải kết quả

RQ1 và RQ2 so sánh các nhóm vụ trên cùng phân bố đặc điểm đã đo được. Chênh lệch giữa đường 20 và 30 mph chưa cho biết điều gì sẽ xảy ra nếu hạ giới hạn tốc độ trên cùng một tuyến. Tương tự, mức đóng góp theo SHAP ở RQ3 chỉ giải thích dự đoán của mô hình.

Ở RQ4, khi thay England bằng [nhóm đối chứng tổng hợp từ các địa phương](reports/causal/local_control/comparison.csv), ước lượng đổi dấu thành +0,79 vụ/tháng. Kết quả chưa đủ để kết luận chính sách làm giảm số vụ KSI trên toàn Wales. Phạm vi này bao gồm cả các tuyến giữ nguyên giới hạn tốc độ.

<a id="dung-thu"></a>

## Dùng thử hệ thống

1. **Xem diễn biến tại Wales.** Trong Số liệu tổng quan, chọn Wales rồi chuyển giữa số vụ và tỷ lệ KSI. Mở Thời gian để so sánh theo giờ, hoặc Bản đồ để tra cứu theo địa bàn. Nếu bản đồ nền không tải được, chọn lưới ngoại tuyến.
2. **So sánh các nhóm.** Dùng Đặc điểm vụ tai nạn để so sánh theo giới hạn tốc độ. Chuyển sang Người thương vong để xem thương tích theo tuổi hoặc vai trò. Đơn vị phân tích lúc này là từng người.
3. **Đối chiếu với mô hình.** Mở Giới hạn tốc độ và Điều kiện chiếu sáng để xem kết quả sau chuẩn hóa. Tại Dự đoán mức độ nghiêm trọng, thử một tình huống và xem kết quả khi thay đổi đặc điểm phương tiện.
4. **Kiểm tra kết luận về chính sách.** Trong Chính sách 20 mph tại Wales, so sánh số vụ với tỷ lệ KSI và xem kết quả khi thay đổi nhóm đối chứng. Tải từng bảng dưới dạng CSV hoặc xuất các bảng của trang ra Excel từ thanh bên.

Bộ lọc năm và quốc gia trên các trang khám phá không thay đổi mẫu của các phân tích chuyên sâu. Xem [hướng dẫn sử dụng và triển khai](docs/web_deploy.md) để kiểm tra phạm vi dữ liệu khi xuất bảng.

<a id="kien-truc"></a>

## Kiến trúc và mã nguồn

![Hai luồng thống kê mô tả và phân tích chuyên sâu cung cấp 29 tệp Parquet cho ứng dụng Streamlit](docs/images/architecture.png)

Hệ thống xử lý dữ liệu và huấn luyện mô hình trước khi chạy web. Ứng dụng đọc 29 tệp Parquet từ [thư mục dữ liệu tổng hợp](data/processed/agg/) để hiển thị kết quả và dự đoán theo tình huống.

| Thành phần | Vai trò |
|---|---|
| [src/etl/](src/etl/) | Tải dữ liệu, giải mã, làm sạch, liên kết bảng và đối chiếu thống kê của Bộ Giao thông Anh (DfT). |
| [notebooks/01_eda.ipynb](notebooks/01_eda.ipynb) | Phân tích khám phá dữ liệu (EDA), xuất [bảng số liệu](reports/eda/) và [biểu đồ](reports/figures/). |
| [src/analysis/](src/analysis/) | Ước lượng hồi quy, huấn luyện XGBoost, hiệu chuẩn và giải thích dự đoán bằng SHAP. |
| [src/causal/](src/causal/) | Đánh giá chính sách, kiểm tra xu hướng trước can thiệp, tính mùa vụ, tự tương quan và độ nhạy của kết quả. |
| [app/](app/) | Giao diện Streamlit, biểu đồ Plotly, bản đồ và chức năng xuất dữ liệu. |
| [tests/](tests/) | Kiểm tra quy trình xử lý, kết quả phân tích, các trang web và gói triển khai. |

## Tài liệu phương pháp

- [RQ1 và RQ2](docs/causal/rq1_rq2_feasibility.md) giải thích cách chọn các nhóm có thể so sánh và giới hạn khi suy luận nhân quả từ dữ liệu tai nạn.
- [RQ3](reports/rq3/recalibration/comparison.csv) đối chiếu kết quả dự đoán trước và sau hiệu chuẩn trên cùng tập kiểm tra năm 2025.
- [Thiết kế RQ4](docs/causal/rq4_design.md) trình bày sơ đồ nhân quả, giả định của phương pháp sai biệt kép và cách quy đổi số vụ ở England. [Từ điển dữ liệu theo tháng](docs/causal/rq4_monthly.md) mô tả phạm vi, thời gian và đơn vị tính của từng biến.

## Kiểm thử và đóng gói

Chạy từ thư mục gốc sau khi cài đặt. Trên Windows, có thể dùng `.venv/Scripts/python.exe` thay cho `python` trong tất cả lệnh dưới đây. Trên Linux và macOS, dùng `.venv/bin/python`.

```powershell
.venv/Scripts/python.exe -m pip check
.venv/Scripts/python.exe -m ruff check app src tests notebooks
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe -m src.package_web
.venv/Scripts/python.exe -m zipfile -t reports/web/STATS19_Streamlit.zip
```

[GitHub Actions](.github/workflows/ci.yml) chạy các bước này trên Windows với Python 3.12 khi có thay đổi được đẩy lên `main` hoặc có pull request vào `main`. Có thể chạy thủ công trong thẻ Actions của GitHub.

Bản tải từ GitHub chạy 92 kiểm thử và bỏ qua một kiểm thử đối chiếu với dữ liệu từng vụ. Chạy lại sau bước tạo bảng phân tích để kiểm tra đủ 93 trường hợp. Gói `reports/web/STATS19_Streamlit.zip` có [hướng dẫn triển khai](docs/web_deploy.md), mã ứng dụng, dữ liệu tổng hợp và mô hình. Gói này không có bộ kiểm thử hay dữ liệu cấp vụ.

<a id="tai-tao"></a>

## Tái tạo kết quả từ dữ liệu gốc

Các bước dưới đây dành cho người muốn tính lại số liệu. Từ thư mục gốc, kích hoạt môi trường bằng `.\.venv\Scripts\Activate.ps1` trong PowerShell hoặc `source .venv/bin/activate` trên Linux và macOS. Nên dùng một bản sao riêng vì các lệnh ghi lại kết quả. Dữ liệu gốc và bảng từng vụ, từng người không được đưa lên GitHub.

### 1. Tải và kiểm tra đầu vào

```sh
python -m src.etl.download
```

DfT cập nhật các tệp `last-5-years` theo thời gian. Trước khi xử lý, đối chiếu các năm 2021-2025 và số dòng với bảng dưới. Nếu kỳ dữ liệu đã đổi, dùng đúng bản phát hành 2021-2025 của DfT và đặt các tệp theo tên trong `src/etl/download.py`. Lệnh tải giữ nguyên tệp đã có.

| Bảng STATS19 của [DfT](https://www.gov.uk/government/statistical-data-sets/road-safety-open-data) | Số dòng |
| --- | ---: |
| Vụ tai nạn (Collisions) | 513.801 |
| Phương tiện (Vehicles) | 937.265 |
| Người thương vong (Casualties) | 652.821 |

Ba bảng liên kết qua mã vụ `collision_index`. Một vụ có thể liên quan đến nhiều phương tiện và nhiều người. Khi phân tích theo vụ, dự án tổng hợp các bản ghi liên quan trước khi nối để mỗi vụ chỉ được tính một lần.

Theo [quy tắc tính KSI](src/etl/clean.py), vụ có người tử vong nhận giá trị 1. Với các vụ còn lại, `ksi_adj` bằng xác suất xếp mức nghiêm trọng do DfT cung cấp trong trường `collision_adjusted_severity_serious`. Trung bình các giá trị này cho [tỷ lệ KSI điều chỉnh](reports/eda/01_by_year.csv). Trên toàn bộ dữ liệu, tỷ lệ KSI gốc là 24,21% và tỷ lệ điều chỉnh là 25,29%.

### 2. Giải mã, làm sạch, liên kết và đối chiếu

```sh
python -m src.etl.codebook
python -m src.etl.clean
python -m src.etl.build
python -m src.etl.ras_check
```

Kiểm tra `data/processed/build_report.json`, `ras_check.csv` và `ras_check_vehicles.csv`. Bảng `collision_analysis.parquet` có một dòng cho mỗi vụ. Bảng `casualty_analysis.parquet` có một dòng cho mỗi người thương vong.

### 3. Phân tích khám phá và mô hình

Mở `notebooks/01_eda.ipynb` trong Jupyter với môi trường đã cài và chạy các ô theo thứ tự. Để xuất HTML, lưu notebook đã chạy, tạo thư mục `reports/html` rồi chạy `python notebooks/export_eda.py`. Mở `01_eda_ket_qua.html` để đọc kết quả hoặc `01_eda.html` để xem cả mã nguồn.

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

### Tùy chọn – Tạo lại các bản nháp báo cáo

Hai tiện ích dưới đây dùng các mẫu cũ và bảng kết quả có sẵn. Chỉ cần chạy khi muốn dựng lại bản nháp. Mỗi lần chạy sẽ ghi lại các tệp cùng tên trong `reports/legacy/`. Các chỉnh sửa thủ công của bản nộp cuối kỳ không có trong mẫu.

```sh
python -m pip install python-docx python-pptx
python -m src.causal.export_progress_2
python -m src.analysis.export_final
```
