# Hệ thống Điểm danh Nhân viên Tự động bằng Nhận diện Khuôn mặt qua Camera IP & Deep Learning

Đồ án tốt nghiệp ngành Công nghệ thông tin — xây dựng hệ thống điểm danh không tiếp xúc kết hợp **Camera IP TP-Link Tapo (RTSP)**, **InsightFace (`buffalo_l`: RetinaFace + ArcFace)**, **FastAPI** và **Flask + SQLite**.

---

## Kiến trúc tổng quan

Hệ thống tách biệt hai thành phần chạy trên hai môi trường ảo (`.venv`) độc lập:

1. **Dịch vụ AI nhận diện khuôn mặt (`face_recognition_service/api.py` – Cổng `8001`):**
   - Xây dựng trên **FastAPI + Uvicorn**, nạp mô hình InsightFace `buffalo_l` (`det_size=(320, 320)`, `det_thresh=0.30`).
   - Lưu vector đặc trưng 512 chiều chuẩn hóa $L_2$ theo thuật toán **Centroid Moving Average** (`db_centroids.pkl`).
   - Cung cấp các endpoint `GET /`, `GET /health`, `POST /recognize` và tài liệu Swagger UI tại `/docs`.

2. **Ứng dụng Web quản trị điểm danh (`app.py`, `web.py` – Cổng `5059`):**
   - Xây dựng trên **Flask + SQLite** (`data/attendance.db`), kết nối 2 luồng Camera IP Tapo qua giao thức **RTSP (TCP/554)** và tìm kiếm vector nội bộ bằng **FAISS (`IndexFlatIP`)**.
   - Tích hợp tính năng *"Chấm công bằng khuôn mặt (AI Service)"* gọi API cổng `8001` với cơ chế chịu lỗi **Fail-safe** (`timeout=3.5s`).
   - Các trang nghiệp vụ: **Giám sát** (`/giam-sat`), **Nhân viên** (`/nhan-vien`), **Lịch sử** (`/lich-su`), **Vị trí** (`/vi-tri`), **Thống kê** (`/thong-ke`), **Đánh giá** (`/danh-gia`), **Tài khoản** (`/tai-khoan`), xuất CSV (`/export.csv`).

---

## Kết quả thực nghiệm trên tập dữ liệu kiểm thử

Kiểm thử trên tập ảnh thực tế gồm **10 danh tính (`P_001` – `P_010`)**, **52 ảnh Train** và **366 ảnh Test** (`threshold = 0.48`):

- **Độ chính xác nhận diện (Accuracy):** **90.44%** (`331 / 366` ảnh)
- **Dưới ngưỡng an toàn (`< 48%` - UNKNOWN):** **9.29%** (`34` ảnh)
- **Không tìm thấy khuôn mặt (`NO_FACE`):** **0.27%** (`1` ảnh)
- **Nhận nhầm người khác:** **0.00%** (`0` ảnh)
- **Độ tương đồng trung bình chính chủ / người khác:** **64.03%** / **12.33%**
- **Tốc độ xử lý trung bình trên CPU:** **~0.169 giây / ảnh** (`61.7s` cho 366 ảnh)

---

## Hướng dẫn cài đặt và khởi chạy

### 1. Yêu cầu hệ thống
- Python **3.11** (Windows 10/11)
- Camera IP TP-Link Tapo bật tài khoản RTSP (hoặc sử dụng bộ ảnh mẫu trong `face_recognition_service/Camera/`)

### 2. Cài đặt môi trường ảo

**Môi trường Web (`/.venv`):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
pip install requests
```

**Môi trường AI Service (`face_recognition_service/.venv`):**
```powershell
cd face_recognition_service
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
cd ..
```

### 3. Cấu hình camera
Sao chép tệp `config.example.json` thành `config.json` và điền IP, tài khoản, mật khẩu RTSP của 2 camera:
```powershell
Copy-Item config.example.json config.json
```

### 4. Khởi chạy hệ thống
- **Cách 1 (Khuyên dùng):** Nhấp đúp chạy tệp `start_all.bat` để tự động bật AI Service (cổng `8001`), Web Flask (cổng `5059`) và mở trình duyệt tới `http://127.0.0.1:5059`.
- **Cách 2 (Thủ công):**
  ```powershell
  # Terminal 1 - AI Service
  .\face_recognition_service\.venv\Scripts\python.exe .\face_recognition_service\api.py

  # Terminal 2 - Web App
  .\.venv\Scripts\python.exe .\web.py
  ```

---

## Tài liệu kèm theo
- Hướng dẫn kiểm thử hệ thống: `HUONG_DAN_TEST_WEB.md` và `HD_TEST.md`
- Kịch bản tạo báo cáo Word: `create_report_docx.py`
