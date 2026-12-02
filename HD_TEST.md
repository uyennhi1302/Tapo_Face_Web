# 📋 HƯỚNG DẪN KIỂM THỬ HỆ THỐNG ĐIỂM DANH & DỊCH VỤ NHẬN DIỆN KHUÔN MẶT

Tài liệu này cung cấp danh sách đối chiếu thay đổi mã nguồn và các bước kiểm thử nhanh 2 kịch bản vận hành hệ thống.

---

## 1. Danh sách xác nhận các file hệ thống cũ đã chỉnh sửa

Chỉ có **duy nhất 2 file** của hệ thống cũ được bổ sung nội dung (không xóa hay thay đổi code cũ), các file còn lại hoàn toàn giữ nguyên:

| File | Trạng thái | Chi tiết nội dung thay đổi |
| :--- | :---: | :--- |
| **`app.py`** | **NGUYÊN VẸN** | Giữ nguyên 100%, không chỉnh sửa bất kỳ dòng nào. |
| **`requirements.txt`** | **NGUYÊN VẸN** | Giữ nguyên 100%, không cài đè thư viện vào môi trường cũ. |
| **`.venv/`** | **NGUYÊN VẸN** | Thư mục môi trường ảo cũ giữ nguyên 100%. |
| **`data/`** | **NGUYÊN VẸN** | CSDL `attendance.db` và `session.key` giữ nguyên cấu trúc. |
| **`config.json`** | **BỔ SUNG 1 DÒNG** | Thêm cấu hình địa chỉ API: `"face_api_url": "http://127.0.0.1:8001/recognize"` |
| **`web.py`** | **BỔ SUNG 2 ĐOẠN** | 1. Thêm khung HTML chức năng *"Chấm công bằng khuôn mặt"* vào giao diện `MONITOR`.<br>2. Thêm hàm xử lý `@app.post("/cham-cong-face")` có bọc khối an toàn `try...except`. |

### Chi tiết thay đổi trực quan:
```diff
--- config.json
+++ config.json
@@ -2,3 +2,4 @@
   "threshold": 0.50,
   "cooldown_seconds": 60,
+  "face_api_url": "http://127.0.0.1:8001/recognize",
   "cameras": [
```

```diff
--- web.py (Thêm vào giao diện MONITOR)
+++ web.py
+<section><h2>Chấm công bằng khuôn mặt (AI Service)</h2>
+<form class=fields method=post action=/cham-cong-face enctype=multipart/form-data>@TOKEN
+<label>Tải ảnh chấm công<input type=file name=photo accept="image/jpeg,image/png" required></label>
+<label>Vị trí / Phòng
+<select name=room>
+{% for cam in cameras %}<option value="{{cam.room}}">{{cam.room}}</option>{% endfor %}
+<option value="Cổng chính">Cổng chính</option>
+</select></label>
+<div><button>Chấm công ngay</button></div>
+</form></section>

--- web.py (Thêm route xử lý an toàn)
+++ web.py
+@app.post("/cham-cong-face")
+@project.staff()
+def cham_cong_face():
+    # Nhận ảnh và gọi sang API cổng 8001
+    # Có khối try...except bắt ConnectionError & Timeout
+    # Nếu nhận diện thành công: ghi nhận vào bảng attendance và báo thành công
+    # Nếu API 8001 tắt: hiển thị cảnh báo nhẹ nhàng, hệ thống cũ KHÔNG bị sập
```

---

## 2. Hướng dẫn kiểm thử nhanh

### 🚀 TRƯỜNG HỢP 1: Bật cả 2 dịch vụ -> Kiểm tra tính năng nhận diện mới

1. **Khởi động**:
   - Nhấp đúp chuột vào file **`start_all.bat`** tại thư mục gốc `f:\Tapo_Face_Web\`.
   - Hệ thống sẽ tự động mở 2 cửa sổ dòng lệnh (API cổng `8001` và Web cổng `5059`) đồng thời tự mở trình duyệt tới địa chỉ `http://127.0.0.1:5059`.
2. **Đăng nhập**:
   - Đăng nhập bằng tài khoản Admin hiện có của bạn.
3. **Thực hiện chấm công**:
   - Tại trang **Giám sát**, cuộn xuống khung **"Chấm công bằng khuôn mặt (AI Service)"**.
   - Bấm **"Choose File"** (Chọn tệp) và chọn 1 ảnh mẫu bất kỳ từ thư mục test:
     - Ví dụ: `f:\Tapo_Face_Web\face_recognition_service\Camera\Test\P_001\20261117_182000_650551_01.jpg`
     - Hoặc: `f:\Tapo_Face_Web\face_recognition_service\Camera\Test\P_008\20261122_183628_024834_02.jpg`
   - Bấm nút **"Chấm công ngay"**.
4. **Kết quả mong đợi**:
   - Màn hình chuyển sang trang **Lịch sử** kèm thông báo màu xanh:
     `✅ Điểm danh thành công: P_001 (P_001) - Độ tin cậy: 69.05%` (hoặc tương tự cho danh tính bạn chọn).
   - Trong bảng lịch sử xuất hiện ngay bản ghi điểm danh mới với ảnh minh chứng, thời gian thực và độ tương đồng.

---

### 🛡️ TRƯỜNG HỢP 2: Tắt API nhận diện -> Kiểm tra tính an toàn của hệ thống cũ

1. **Tắt API nhận diện**:
   - Tìm cửa sổ dòng lệnh có tiêu đề **`AI Face Recognition Service (Port 8001)`** và bấm dấu **[X]** để tắt đi (hoặc nhấn `Ctrl + C`).
   - Lúc này chỉ còn cửa sổ Web cũ (`Port 5059`) đang chạy.
2. **Kiểm tra chức năng chấm công khuôn mặt**:
   - Quay lại trang web `http://127.0.0.1:5059/giam-sat`.
   - Chọn một ảnh bất kỳ và bấm **"Chấm công ngay"**.
   - **Kết quả mong đợi**: Web **không bị đơ, không bị văng lỗi mã 500 hay sập server**, mà hiển thị thông báo rõ ràng:
     `⚠️ Dịch vụ AI nhận diện khuôn mặt (cổng 8001) hiện chưa bật. Vui lòng khởi động API service để sử dụng tính năng này.`
3. **Kiểm tra các chức năng cũ**:
   - Bấm chuyển qua các trang: **Giám sát** (bật camera), **Nhân viên**, **Lịch sử**, **Vị trí**, **Thống kê**, **Tài khoản**.
   - Thử thêm mới nhân viên, xem danh sách.
   - **Kết quả mong đợi**: Tất cả các tính năng của hệ thống cũ vẫn hoạt động trơn tru, ổn định bình thường 100%.

---

## 3. Cách tắt toàn bộ hệ thống
- Để dừng hệ thống, bạn chỉ cần đóng 2 cửa sổ dòng lệnh đang chạy (`Port 8001` và `Port 5059`).
- Lần tiếp theo sử dụng, chỉ cần nhấp đúp file `start_all.bat` là hệ thống tự khởi động lại.
