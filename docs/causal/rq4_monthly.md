# Dữ liệu RQ4 theo tháng

Mở [bảng số liệu theo tháng](../../reports/causal/rq4_monthly.csv) và [bảng đối chiếu](../../reports/causal/rq4_filter_counts.csv) để kiểm tra số tháng, số vụ và tổng KSI điều chỉnh theo phạm vi, địa bàn và giai đoạn.

Để tạo lại dữ liệu, chạy `python -m src.causal.prepare_data` từ thư mục gốc sau khi có `data/processed/collision_analysis.parquet`. Lệnh này cũng tạo `reports/causal/rq4_monthly.parquet` trên máy để các mô hình đọc.

## Cách chọn dữ liệu

Trong 513.801 vụ, chọn 493.271 vụ ở England hoặc Wales theo mã địa phương ONS của nơi xảy ra vụ. Loại 20.530 vụ ở Scotland. Mỗi phạm vi dưới đây có 120 dòng, mỗi dòng là một địa bàn trong một tháng. Các phạm vi chồng lấn. Chọn một phạm vi trước khi tính tổng.

| scope | Cách chọn | Số vụ |
|---|---|---:|
| all_roads | Mọi đường tại England và Wales, dùng cho phân tích chính | 493.271 |
| urban_20_30 | Đường đô thị có giới hạn ghi nhận tại thời điểm xảy ra vụ bằng 20 hoặc 30 mph | 301.479 |
| without_dyfed_powys | Từ phạm vi mọi đường, loại mọi vụ do Dyfed-Powys ghi nhận trong cả kỳ | 488.196 |

Bảng mức vụ chưa xác định được từng đoạn đường thuộc diện áp dụng trước chính sách. Phạm vi urban_20_30 chỉ phục vụ so sánh bổ sung. Khi chia theo tuần hoặc ngày, dùng ngày xảy ra vụ trong bảng nguồn với mốc 17/9/2023.

## Các trường

| Trường | Ý nghĩa và đơn vị |
|---|---|
| scope, country, month | Khóa gồm phạm vi, địa bàn và ngày đầu tháng |
| event_time | Số tháng so với tháng 9/2023, từ −32 đến 27 |
| phase | pre là 32 tháng trước, transition là tháng 9/2023, post là 27 tháng sau |
| treated | 1 ở Wales, 0 ở England trong mọi tháng |
| post | 0 trước, 1 sau, để trống tháng chuyển tiếp |
| treatment | treated nhân post, để trống tháng chuyển tiếp ở cả hai địa bàn để loại tháng này nhất quán |
| n_collisions | Số vụ có người thương vong được ghi nhận |
| n_ksi_adj | Tổng ksi_adj ở mức vụ, đơn vị là số vụ KSI ước tính |
| n_ksi_raw | Số vụ được phân loại ban đầu là tử vong hoặc nghiêm trọng |
| n_injury_based | Số vụ ghi nhận bằng hệ thống phân loại dựa trên thương tích |
| ksi_rate_adj | 100 × n_ksi_adj / n_collisions, đơn vị % |
| injury_based_share | 100 × n_injury_based / n_collisions, đơn vị % |

Tháng có dữ liệu nguồn nhưng bộ lọc chọn được 0 vụ mang số đếm 0 và tỷ lệ trống. Khi gộp nhiều tháng để tính tỷ lệ chung, cộng tử số và mẫu số rồi mới chia.
