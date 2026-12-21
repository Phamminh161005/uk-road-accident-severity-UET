# RQ1 và RQ2 – Khả năng so sánh các nhóm tai nạn

Nghiên cứu ước lượng mối liên hệ giữa đặc điểm đường và tỷ lệ KSI điều chỉnh trong các vụ tai nạn đã ghi nhận. Dữ liệu chưa đủ để xác định tác động của việc thay đổi giới hạn tốc độ hoặc lắp đèn trên cùng một tuyến đường.

## 1. Câu hỏi, can thiệp và kết quả

| | RQ1 – Giới hạn tốc độ | RQ2 – Chiếu sáng |
|---|---|---|
| Câu hỏi cụ thể cho phân tích mức vụ | Trong các vụ trên đường 20 hoặc 30 mph, tỷ lệ KSI điều chỉnh khác nhau bao nhiêu khi xét đặc điểm đường? | Trong các vụ xảy ra khi trời tối, tỷ lệ KSI điều chỉnh khác nhau bao nhiêu giữa nơi có đèn đang sáng và nơi không có hệ thống chiếu sáng? |
| Can thiệp giả định | Đổi giới hạn niêm yết trên cùng đoạn đường từ 30 xuống 20 mph | Trang bị và vận hành đèn đường ở nơi trước đó không có đèn |
| Đối tượng hiện có | Một vụ được cảnh sát ghi nhận trên đường mang một trong hai giới hạn | Một vụ thuộc đúng một trong hai mã ánh sáng nói trên. Loại ban ngày, đèn tắt và trạng thái chiếu sáng chưa xác định |
| Kết quả | Mỗi vụ dùng ksi_adj, trung bình nhóm nhân 100 cho tỷ lệ KSI điều chỉnh | Cùng cách tính như RQ1 |
| Nếu có dữ liệu tuyến để nghiên cứu tác động | ATE có thể định nghĩa là chênh lệch số vụ KSI kỳ vọng trên mỗi đoạn đường đủ điều kiện trong một năm dưới hai giới hạn | ATE tương tự cho số vụ KSI ban đêm trên đoạn đường. Có thể xét CATE theo loại khu vực xác định trước can thiệp |

## 2. Thực tế có bao nhiêu vụ để so sánh?

Nguồn là 513.801 vụ trong bảng collision_analysis.parquet, giai đoạn 2021–2025, gồm England, Wales và Scotland. Đây là tỷ lệ thô theo nhóm, tính trước khi điều chỉnh đặc điểm đường hoặc thời gian. Từ “điều chỉnh” trong tên KSI chỉ việc DfT điều chỉnh cách ghi nhận thương tích.

| Câu hỏi | Điều kiện quan sát | Số vụ | Tỷ lệ KSI điều chỉnh |
|---|---|---:|---:|
| RQ1 | Đường 30 mph | 267.325 | 23,61% |
| RQ1 | Đường 20 mph | 88.096 | 20,42% |
| RQ2 | Trời tối, không có đèn đường | 27.438 | 36,69% |
| RQ2 | Trời tối, đèn đường đang sáng | 105.834 | 26,00% |

Chênh lệch thô tính từ số liệu chưa làm tròn là −3,18 điểm phần trăm cho nhóm 20 mph so với 30 mph và −10,69 điểm phần trăm cho nhóm đèn đang sáng so với nơi không có đèn đường. [Bảng tử số và mẫu số](../../reports/causal/rq1_rq2/arms.csv).

## 3. Mức độ có thể so sánh trên các đặc điểm quan sát được

Với RQ1, gom các vụ có cùng quốc gia (country), năm, hạng đường, loại đường và khu vực thành thị hoặc nông thôn. Với RQ2, xét thêm giới hạn tốc độ và khung giờ 4 tiếng. Mẫu số là tất cả vụ thỏa bộ lọc của từng câu hỏi. Những vụ thiếu một trong các đặc điểm phân nhóm chỉ còn trong mẫu số. Tử số là số vụ thuộc các nhóm có đủ số quan sát ở cả hai phía.

| Phép kiểm tra | RQ1 | RQ2 |
|---|---:|---:|
| Số vụ thỏa bộ lọc | 355.421 | 133.272 |
| Đủ thông tin phân nhóm | 342.958 | 130.588 |
| Có ít nhất 1 vụ mỗi phía | 341.731 (96,15%) | 110.911 (83,22%) |
| Có ít nhất 10 vụ mỗi phía | 335.988 (94,53%) | 59.287 (44,49%) |

Ngưỡng 10 vụ là lựa chọn để khảo sát độ nhạy của phép phân nhóm. Nó chưa kiểm tra được các yếu tố chưa đo hoặc xác suất nhận can thiệp ở từng đoạn đường. Riêng RQ2, với ngưỡng này, tỷ lệ còn 37,37% ở thành thị và 60,02% ở nông thôn. Vì hai câu hỏi dùng tập đặc điểm khác nhau, các tỷ lệ phụ thuộc vào cách chia nhóm. [Bảng chi tiết theo khu vực](../../reports/causal/rq1_rq2/support.csv).

## 4. Vì sao chưa thể diễn giải hai chênh lệch là tác động?

**RQ1.** Mật độ dân cư, chức năng tuyến và lịch sử an toàn có thể ảnh hưởng đến quyết định đặt biển 20 mph, đồng thời liên quan đến mức độ nghiêm trọng của tai nạn. Tốc độ xe thực tế nằm trên đường tác động từ biển giới hạn tới hậu quả va chạm. Tốc độ niêm yết tại ngày xảy ra vụ chưa cho biết tuyến đã đổi giới hạn khi nào.

**RQ2.** Tuyến đông người hoặc có nhiều giao lộ có thể được ưu tiên lắp đèn. Lưu lượng và loại người đi đường cũng có thể ảnh hưởng đến thương tích. Cột ánh sáng mô tả hiện trường của vụ tai nạn. Để đánh giá việc lắp đèn cần biết đoạn đường nào lắp, thời điểm nào và thời gian vận hành.

**Vấn đề chung của hai câu hỏi.** Cả giảm tốc độ lẫn chiếu sáng đều có thể làm thay đổi việc tai nạn có xảy ra và có người bị thương hay không. STATS19 chỉ cho quan sát vụ có người thương vong được cảnh sát ghi nhận. Nếu can thiệp giúp tránh một số vụ nhẹ, thành phần những vụ còn lại có thể thay đổi dù mức nguy hiểm chung giảm. Bảng mức vụ cũng thiếu những đoạn đường và thời kỳ không ghi nhận vụ nào. Vì thế, một chênh lệch giữa các vụ đã xảy ra không trực tiếp trả lời câu hỏi can thiệp sẽ thay đổi số vụ nặng trên cùng mạng đường bao nhiêu.

## 5. Phương pháp và kết quả

Cả hai phân tích dùng hồi quy logit phân số cho `ksi_adj`. Với mỗi vụ đủ thông tin, mô hình dự đoán KSI điều chỉnh lần lượt ở hai trạng thái so sánh, giữ nguyên các đặc điểm còn lại. Trung bình các dự đoán ở mỗi trạng thái cho tỷ lệ chuẩn hóa trên cùng một mẫu.

- [RQ1](../../reports/rq1/standardized_ksi.csv) so sánh 20 mph với 30 mph. Trên 329.933 vụ đủ thông tin, chênh lệch là −1,79 điểm phần trăm. Trên mẫu thu hẹp, chênh lệch là −1,81 điểm phần trăm.
- [RQ2](../../reports/rq2/standardized_ksi.csv) so sánh nơi đèn đường đang sáng với nơi không có hệ thống đèn khi trời tối. Khi thu hẹp mẫu từ 123.320 xuống 54.755 vụ, chênh lệch thu hẹp từ −1,88 còn −1,04 điểm phần trăm.

Muốn đánh giá tác động của can thiệp, cần biết đoạn đường nào đủ điều kiện, thời điểm thay đổi, lưu lượng giao thông và lịch sử tai nạn, kể cả những tháng không có vụ nào. Xem [đánh giá dữ liệu cấp đoạn đường](../../reports/causal/segment_feasibility/).

Để tái tạo các bảng, chạy `python -m src.causal.rq1_rq2_feasibility` sau khi tạo bảng mức vụ, sau đó chạy hai mô hình theo [hướng dẫn tái tạo](../../README.md#tai-tao).
