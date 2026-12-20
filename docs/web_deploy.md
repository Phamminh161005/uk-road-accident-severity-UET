# Hướng dẫn chạy bản web STATS19

Giải nén toàn bộ gói rồi mở terminal ở thư mục chứa `requirements.txt`. Máy cần Python 3.12 và kết nối mạng khi cài các thư viện. Các lệnh sau dùng PowerShell trên Windows.

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -m streamlit run app/Home.py --server.address=127.0.0.1
```

Mở http://localhost:8501. Dừng máy chủ bằng Ctrl+C. Để triển khai trên máy chủ riêng, dùng Python 3.12 và điểm vào `app/Home.py`. Giữ nguyên cấu trúc thư mục từ gốc gói. Trên Linux, XGBoost cần thư viện thời gian chạy OpenMP. Tệp `packages.txt` trong gói ghi tên gói cho Debian.

## Dữ liệu và tải kết quả

- Dữ liệu STATS19 của Bộ Giao thông Anh (DfT), giai đoạn 2021–2025. Các bảng tổng hợp và mô hình nằm trong `data/processed/agg/`. Sơ đồ nhân quả nằm ở `docs/causal/dag.png`. Gói không chứa dữ liệu từng vụ hay báo cáo Word.
- Tại các trang có bảng, nút CSV nằm dưới từng bảng. Nút Excel ở cuối thanh bên tải các bảng của trang theo lựa chọn hiện tại, kể cả các bảng trong mục thu gọn và các thẻ đã được tạo. Trên màn hình hẹp, mở thanh bên để thấy nút. Khi đổi bộ lọc, tải lại để nhận kết quả mới.
- Các bộ lọc khám phá theo năm và quốc gia không áp dụng cho phân tích chuyên sâu. Với trang chính sách, dữ liệu địa bàn dùng mã hành chính nơi xảy ra tai nạn. Các phép kiểm tra bổ sung trong thẻ Độ nhạy dùng toàn Wales.
- Nếu bản đồ nền không tải được, dùng chế độ lưới ngoại tuyến. Để kiểm tra máy chủ, mở đường dẫn `/_stcore/health`. Thử cả tình huống giả định ở trang Dự đoán để xác nhận mô hình hoạt động.
