# Prioris

Ứng dụng Streamlit xếp hạng khách hàng để giới thiệu tiền gửi kỳ hạn. Dự án môn Cấu trúc dữ liệu tài chính và giải thuật của nhóm N5 DSA, HUB.

## Chạy trên máy cá nhân

Dùng Python 3.12. Trên Windows, nhấp đúp vào `Mo_Streamlit.bat` để tạo môi trường riêng, cài thư viện và mở ứng dụng. Lần đầu cần Internet.

Hoặc mở terminal tại thư mục chứa `app.py` và chạy trong môi trường Python của dự án.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## Đưa lên GitHub và Streamlit Community Cloud

1. Giải nén rồi mở thư mục chứa `app.py`. Tạo repo trống trên GitHub, ví dụ `prioris`.
2. Mở terminal tại thư mục vừa giải nén. Thay YOUR_USERNAME bằng tên tài khoản GitHub trong các lệnh dưới đây.

```bash
git init -b main
git add .
git commit -m "Initial release of Prioris"
git remote add origin https://github.com/YOUR_USERNAME/prioris.git
git push -u origin main
```

3. Kiểm tra thư mục gốc trên GitHub có `app.py`, `ranking.py`, `requirements.txt`, `.streamlit/config.toml`, `assets/` và `data/bank-full.csv`.
4. Mở [Streamlit Community Cloud](https://share.streamlit.io/), tạo ứng dụng từ repo vừa đẩy lên. Chọn nhánh `main`, tệp chạy `app.py` và Python 3.12 trong phần cài đặt nâng cao. Chọn Deploy.

## Chạy thử

- **Tổng quan** hiển thị 500 hồ sơ minh họa với trạng thái liên hệ mô phỏng.
- **Hồ sơ khách hàng** cho phép tra cứu, thêm hồ sơ, cập nhật trạng thái và nhập hoặc xuất CSV. Trong mục Nhập CSV có tệp mẫu. Xác nhận nhập sẽ thay toàn bộ danh sách của phiên.
- **Chấm điểm** cho phép thử một hồ sơ hoặc tải bảng điểm của cả danh sách.
- **Danh sách ưu tiên** cho phép chọn K và so sánh Heap với Sorting. Thử K bằng 5, ghi nhận một cuộc gọi rồi kiểm tra danh sách được xếp lại.
- **Đánh giá mô hình** hiển thị Precision@K và thời gian chọn Top-K.

Dữ liệu chỉnh sửa chỉ lưu trong phiên. Hãy xuất CSV trước khi tải lại trang hoặc đóng ứng dụng.

## Mã nguồn và dữ liệu

- `app.py` quản lý các trang và trạng thái phiên. `assets/` chứa ảnh, phông chữ, CSS và JavaScript cho điều hướng, chuyển động và tuyết.
- `ranking.py` chia dữ liệu phân tầng 70/15/15, huấn luyện hồi quy logistic và xếp hạng các hồ sơ chưa liên hệ bằng `heapq.nsmallest` hoặc `sorted`. Mô hình dùng 5 biến gồm số dư, số lần liên hệ trước, kết quả chiến dịch trước, vay mua nhà và vay cá nhân.
- Dữ liệu [Bank Marketing](https://doi.org/10.24432/C5K306) của Moro, Rita và Cortez (2014), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Mã hồ sơ và trạng thái liên hệ được tạo khi chạy.
- Phông Montserrat đi kèm giấy phép trong `assets/mont-LICENSE.txt`. [Ảnh minh họa phân tích trên Unsplash](https://images.unsplash.com/photo-1460925895917-afdab827c52f). Ảnh chuyên viên và biểu tượng được tạo bằng AI.
