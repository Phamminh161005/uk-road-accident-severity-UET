# RQ4 – Thiết kế đánh giá chính sách 20 mph tại Wales

## 1. Câu hỏi và đại lượng cần ước lượng

Sau khi Wales hạ giới hạn tốc độ mặc định từ 30 xuống 20 mph trên các đường thuộc diện áp dụng ngày 17/9/2023, mỗi tháng có thêm hoặc bớt bao nhiêu vụ KSI ước tính được cảnh sát ghi nhận trên toàn Wales so với tình huống Wales tiếp tục chính sách cũ? Một số đoạn đường được miễn áp dụng. England là địa bàn đối chứng chính. [Phạm vi chính sách và thay đổi ghi nhận tại Wales](https://www.gov.wales/reported-road-casualties-2023-html).

Phân tích hướng tới ước lượng tác động trung bình đối với địa bàn áp dụng chính sách (ATT). Đơn vị là số vụ KSI điều chỉnh mỗi tháng. Mỗi tháng trong 27 tháng từ 10/2023 đến 12/2025 có trọng số bằng nhau.

Với số vụ, [mã ước lượng](../../src/causal/did.py) lấy số vụ trung bình tháng tại Wales chia cho số vụ trung bình tháng tại England trong 32 tháng trước chính sách. Nhân hệ số này với số vụ trung bình tháng tại England sau chính sách để tính mức dự kiến tại Wales. Ước lượng bằng số vụ quan sát tại Wales trừ mức dự kiến. Mỗi chỉ tiêu số vụ có hệ số quy đổi riêng.

Với tỷ lệ KSI, nghiên cứu lấy mức thay đổi từ trước đến sau chính sách ở Wales trừ mức thay đổi cùng kỳ ở England, tính theo điểm phần trăm. Các tỷ lệ tháng được tính trước khi lấy trung bình theo giai đoạn.

| Chỉ số theo địa bàn và tháng | Cách tính | Ý nghĩa |
|---|---|---|
| Số vụ KSI ước tính | Tổng ksi_adj | Số vụ có người tử vong hoặc bị thương nặng sau điều chỉnh, có thể là số thập phân |
| Tổng số vụ có người thương vong được ghi nhận | Đếm mã vụ duy nhất | Quy mô các vụ trong dữ liệu |
| Tỷ lệ KSI điều chỉnh | Tổng ksi_adj chia tổng số vụ, nhân 100 | Mức độ nghiêm trọng trong các vụ được ghi nhận, nối tiếp câu hỏi ban đầu trong EDA |

Theo hàm add_ksi trong [mã xử lý](../../src/etl/clean.py), vụ tử vong nhận 1, các vụ khác nhận xác suất xếp mức nặng do DfT cung cấp cho chính vụ đó. Đã đối chiếu công thức trên toàn bảng. Chính sách có thể thay đổi cả số vụ và thành phần các vụ còn xảy ra. Vì vậy, tỷ lệ KSI có thể tăng dù số vụ KSI giảm. Muốn tính nguy cơ trên mỗi km di chuyển cần thêm dữ liệu lưu lượng.

## 2. Phạm vi và kiểm tra dữ liệu

Đã rà soát [danh sách 66 trường mức vụ](../../reports/eda/01_variable_list_collision.csv) và kiểm tra trực tiếp collision_analysis.parquet. Có 513.801 mã vụ duy nhất. Mọi ksi_adj đều có giá trị từ 0 đến 1. Phân địa bàn theo tiền tố W hoặc E của local_authority_ons_district vì chính sách phụ thuộc nơi xảy ra vụ. Có một vụ ở Wales do cảnh sát England ghi nhận.

| Nơi xảy ra vụ | 01/2021–08/2023 (32 tháng) | 09/2023 (chuyển tiếp) | 10/2023–12/2025 (27 tháng) |
|---|---:|---:|---:|
| Wales | 8.828 | 306 | 6.654 |
| England | 256.113 | 8.359 | 213.011 |

Bảng đếm mọi vụ có người thương vong được ghi nhận trên mọi loại đường. Phân tích chính tách tháng 9/2023 vì chính sách có hiệu lực giữa tháng. Ước lượng toàn địa bàn bao gồm cả các tuyến được miễn và thay đổi do người đi đường chọn tuyến khác. Để ước lượng riêng trên các tuyến thuộc diện áp dụng cần bản đồ hoặc danh mục tuyến xác định từ trước chính sách. Giới hạn tốc độ ghi tại thời điểm tai nạn có thể đã thay đổi do chính sách.

## 3. Đọc sơ đồ nhân quả

![Sơ đồ các quan hệ giả định cho chính sách Wales](dag.png)

Mũi tên thể hiện giả định về chiều tác động. Đọc hàng giữa từ trái sang phải. Ở cấp địa bàn, chính sách có thể thay đổi giới hạn niêm yết, từ đó thay đổi tốc độ di chuyển và số vụ gây tử vong hoặc thương tích nặng. Tốc độ thực tế cần nguồn đo riêng. [Dữ liệu giám sát tốc độ của Transport for Wales](https://www.gov.wales/vehicle-speed-monitoring-data).

| Quan hệ trên hình | Lý do đưa vào thiết kế |
|---|---|
| Địa bàn và thời kỳ → chính sách | Chỉ định can thiệp dựa vào nơi và thời điểm, kể cả khi một tuyến cụ thể được miễn |
| Địa bàn và thời kỳ → số vụ KSI thực tế | Quy mô giao thông, mùa vụ và thay đổi hạ tầng có thể tạo khác biệt giữa hai chuỗi |
| Chính sách → giới hạn niêm yết → tốc độ di chuyển → số vụ KSI thực tế | Cơ chế giả định qua tốc độ và hậu quả va chạm |
| Chính sách → lựa chọn tuyến và lưu lượng → số vụ KSI thực tế | Việc đổi tuyến có thể làm thay đổi số lượt xe đi qua từng khu vực |
| Số vụ KSI thực tế → số vụ KSI ước tính từ STATS19 | Dữ liệu chỉ bao phủ vụ có người thương vong được cảnh sát ghi nhận |
| Địa bàn và thời kỳ → cách ghi nhận → số vụ KSI ước tính | Thời điểm đổi hệ thống phân loại khác nhau giữa lực lượng cảnh sát. Dyfed-Powys chuyển sang CRaSH ngày 15/5/2023 |

## 4. Vai trò biến và quyết định điều chỉnh

| Vai trò | Biến hoặc dữ liệu | Cách sử dụng |
|---|---|---|
| Can thiệp (treatment) | Địa bàn theo mã ONS và date | Wales sau ngày hiệu lực nhận 1, các quan sát khác nhận 0 |
| Kết quả (outcome) | ksi_adj và collision_index | Tổng hợp thành ba chỉ số ở mục 1 |
| Nguồn gây nhiễu tiềm tàng | Địa bàn, thời gian, thay đổi riêng ở Wales như một chính sách an toàn đường bộ đồng thời | DiD xét khác biệt cố định giữa địa bàn và diễn biến chung theo thời gian. Cần tra cứu thay đổi riêng từng địa bàn và kiểm tra diễn biến trước can thiệp |
| Biến trung gian (mediators) | speed_limit sau chính sách, tốc độ thực, lựa chọn tuyến và lưu lượng sau chính sách | Giữ các cơ chế này trong tổng tác động. Tốc độ thực và lưu lượng mạng đường cần nguồn ngoài |
| Đặc điểm trước can thiệp | Loại đường, khu vực và lưu lượng ban đầu | Có thể dùng để chọn địa bàn hoặc tuyến tương đồng nếu đo được trước chính sách trên mạng đường |
| Cách đo kết quả | police_force, collision_injury_based, ksi_raw | So sánh KSI gốc với điều chỉnh. Lặp lại phân tích sau khi loại Dyfed-Powys trong toàn bộ kỳ |
| Đặc điểm các vụ đã xảy ra | Thương vong, phương tiện, người điều khiển, thời tiết tại vụ | Phân bố các trường này phụ thuộc những vụ nào xảy ra và được ghi nhận. Dữ liệu khí tượng theo địa bàn và tháng phù hợp hơn để xét cú sốc thời tiết |

## 5. Điều kiện diễn giải

Với số vụ, giả định xu hướng song song trên thang tương đối có nghĩa là nếu Wales giữ quy định cũ, số vụ trung bình tại Wales và England sẽ thay đổi theo cùng tỷ lệ. [Kiểm tra trước chính sách](../../reports/causal/pretrends/diagnostics.csv) cho thấy kết quả phụ thuộc vào giai đoạn so sánh.

[Ước lượng chính](../../reports/causal/did/estimates.csv) là −4,52 vụ KSI điều chỉnh mỗi tháng. Khoảng tin cậy 95% từ −12,23 đến +3,19 chứa 0. Khi [xét thêm mùa vụ](../../reports/causal/diagnostics/seasonality.csv), chênh lệch còn −2,89 vụ mỗi tháng. Khi dùng [đối chứng tổng hợp từ các địa phương](../../reports/causal/local_control/comparison.csv), chênh lệch là +0,79 vụ mỗi tháng.

Do ước lượng đổi dấu theo nhóm đối chứng, chưa đủ bằng chứng để quy phần chênh lệch cho chính sách. Phân tích toàn Wales cũng chưa tách riêng được những tuyến thực sự chuyển từ 30 xuống 20 mph.
