# 📖 HƯỚNG DẪN KIỂM TRA HỆ THỐNG (MANUAL TEST)

Tài liệu hướng dẫn kiểm tra nhanh dành cho người không chuyên code. Các bước được viết bám sát đúng giao diện, tên nút bấm và đường dẫn thực tế của hệ thống.

---

## 1. Cách khởi chạy hệ thống

### Cách 1: Bấm chạy tự động 1 chạm (Khuyên dùng)
- Vào thư mục dự án `f:\Tapo_Face_Web\`
- Nhấp đúp chuột vào file: **`start_all.bat`**
- Hệ thống sẽ tự động bật 2 cửa sổ chạy ngầm và tự mở trình duyệt web.

### Cách 2: Bật thủ công bằng dòng lệnh (Nếu cần kiểm tra riêng)
Mở 2 cửa sổ PowerShell/CMD và gõ lần lượt:
- **Cửa sổ 1 (Bật API AI nhận diện):**
  ```powershell
  & "f:\Tapo_Face_Web\face_recognition_service\.venv\Scripts\python.exe" "f:\Tapo_Face_Web\face_recognition_service\api.py"
  ```
- **Cửa sổ 2 (Bật Web hệ thống):**
  ```powershell
  & "f:\Tapo_Face_Web\.venv\Scripts\python.exe" "f:\Tapo_Face_Web\web.py"
  ```

👉 **Đường dẫn truy cập Web:** [http://127.0.0.1:5059](http://127.0.0.1:5059)  
*(Đăng nhập bằng tài khoản Quản lý / Admin của bạn)*

---

## 2. Checklist kiểm tra tính năng cũ (Đảm bảo không bị ảnh hưởng)

Sau khi đăng nhập vào [http://127.0.0.1:5059](http://127.0.0.1:5059), bạn bấm thử qua các mục trên thanh menu ngang để kiểm tra:

- [ ] **Trang Giám sát (`/giam-sat`):**
  - Bấm nút **"Bật hai camera"** -> Khung camera hiển thị trạng thái kết nối với 2 phòng.
  - Chọn chế độ **"Tự động"** hoặc **"Có người kiểm soát"** -> Bấm nút **"Lưu chế độ"** -> Web thông báo thành công.
- [ ] **Trang Nhân viên (`/nhan-vien`):**
  - Danh sách nhân viên bên dưới vẫn hiển thị đầy đủ thông tin (Mã, Họ tên, Chức vụ, Bộ phận, Điện thoại).
  - Khung tìm kiếm nhân viên hoạt động bình thường khi gõ từ khóa.
- [ ] **Trang Lịch sử (`/lich-su`):**
  - Hiển thị bảng lịch sử điểm danh với các cột (Mã, Họ tên, Phòng, Thời gian, Tương đồng, Trạng thái, Minh chứng).
  - Bấm thử link **"Xem ảnh"** ở cột Minh chứng -> Mở tab mới hiển thị đúng ảnh chụp.
  - Bấm thử link **"Xuất toàn bộ lịch sử CSV"** -> Trình duyệt tải về file `diem_danh.csv` mở được bằng Excel.
- [ ] **Trang Vị trí (`/vi-tri`):**
  - Bảng hiển thị vị trí phòng và lần cuối cùng ghi nhận của nhân viên.
- [ ] **Trang Thống kê (`/thong-ke`):**
  - Bảng tổng hợp số lượt và số nhân viên theo từng phòng hôm nay.
- [ ] **Trang Tài khoản (`/tai-khoan`) (nếu là Admin):**
  - Danh sách tài khoản Admin/Quản lý hiển thị bình thường.

---

## 3. Checklist kiểm tra tính năng nhận diện gương mặt mới

Tính năng mới nằm ngay tại trang **Giám sát** (`http://127.0.0.1:5059/giam-sat`), khung **"Chấm công bằng khuôn mặt (AI Service)"**.

### ✅ Bài test 3.1: Nhận diện người có trong tập dữ liệu (Đúng người)
1. Tại khung **"Chấm công bằng khuôn mặt (AI Service)"**, bấm nút **"Choose File"** (Chọn tệp).
2. Chọn một trong các file ảnh mẫu sau:
   - `f:\Tapo_Face_Web\face_recognition_service\Camera\Test\P_001\20261117_182000_650551_01.jpg` (Ảnh nhân viên P_001)
   - Hoặc: `f:\Tapo_Face_Web\face_recognition_service\Camera\Test\P_008\20261122_183628_024834_02.jpg` (Ảnh nhân viên P_008)
3. Chọn vị trí phòng (ví dụ: *Phòng 1* hoặc *Cổng chính*).
4. Bấm nút **"Chấm công ngay"**.
- [ ] **Kết quả đúng phải thấy:**
  - Web tự động chuyển sang trang **Lịch sử** (`/lich-su`).
  - Phía trên có thông báo màu xanh:  
    `✅ Điểm danh thành công: P_001 (P_001) - Độ tin cậy: 69.05%` (hoặc tương tự với mã người bạn chọn).
  - Dòng đầu tiên của bảng Lịch sử xuất hiện lượt điểm danh vừa rồi với đầy đủ ảnh minh chứng.

---

### ⚠️ Bài test 3.2: Tải ảnh không có khuôn mặt (Phong cảnh / đồ vật)
1. Bấm **"Choose File"** và chọn 1 ảnh không có người (ví dụ ảnh chụp mặt bàn, logo, icon, hoặc phong cảnh).
2. Bấm nút **"Chấm công ngay"**.
- [ ] **Kết quả đúng phải thấy:**
  - Web ở lại trang và hiển thị thông báo:  
    `Nhận diện không thành công: Không tìm thấy khuôn mặt trong ảnh`
  - Không có lượt điểm danh rác nào được lưu vào lịch sử.

---

### ⚠️ Bài test 3.3: Tải ảnh người lạ chưa từng đăng ký
1. Bấm **"Choose File"** và chọn ảnh một người hoàn toàn xa lạ (ảnh tải trên mạng không nằm trong danh sách P_001 đến P_010).
2. Bấm nút **"Chấm công ngay"**.
- [ ] **Kết quả đúng phải thấy:**
  - Web ở lại trang và hiển thị thông báo:  
    `Nhận diện không thành công: Độ tương đồng dưới ngưỡng an toàn (48.0%)`
  - Hệ thống từ chối ghi nhận điểm danh, đảm bảo bảo mật.

---

## 4. Kiểm tra an toàn & Cách báo lỗi nếu gặp sự cố

### 🛡️ Bài test 4.1: Kiểm tra cơ chế an toàn khi API AI bị tắt
Mục đích: Đảm bảo nếu module AI gặp sự cố thì web cũ **vẫn sống 100%**, không bị sập.

1. Tìm cửa sổ đen có tiêu đề **`AI Face Recognition Service (Port 8001)`** và bấm dấu **[X]** để tắt đi (hoặc nhấn tổ hợp phím `Ctrl + C`).
2. Lúc này cổng 8001 đã tắt, chỉ còn web cổng 5059 đang chạy.
3. Trên web, chọn 1 ảnh bất kỳ và bấm **"Chấm công ngay"**.
- [ ] **Kết quả đúng phải thấy:**
  - Web **KHÔNG bị đơ, KHÔNG bị sập, KHÔNG bị văng màn hình trắng lỗi 500**.
  - Hiển thị dòng chữ thông báo bảo vệ:  
    `⚠️ Dịch vụ AI nhận diện khuôn mặt (cổng 8001) hiện chưa bật. Vui lòng khởi động API service để sử dụng tính năng này.`
  - Các trang khác (Xem camera, Thêm nhân viên, Xuất CSV) vẫn bấm và chạy bình thường.

---

### 🔍 Cách kiểm tra lỗi nhanh bằng F12 (Console)

Nếu có bất kỳ thao tác nào bấm mà không thấy phản hồi hoặc xảy ra sự cố:

1. Nhấn phím **`F12`** trên bàn phím máy tính (hoặc bấm chuột phải vào trang web -> chọn **Inspect / Kiểm tra**).
2. Bấm vào tab **`Console`** ở thanh menu trên cùng của cửa sổ vừa hiện ra.
3. Nhìn xem có dòng chữ màu đỏ nào xuất hiện hay không.

---

### 📝 Mẫu thông tin cần copy gửi lại cho AI khi gặp lỗi

Nếu có lỗi phát sinh, bạn chỉ cần copy nguyên mẫu dưới đây, điền thông tin và gửi lại cho tôi:

```text
BÁO CÁO LỖI KIỂM THỬ:
1. Thao tác vừa thực hiện: (Ví dụ: Bấm nút "Chấm công ngay" với ảnh P_001)
2. Hiện tượng thấy trên màn hình: (Ví dụ: Web xoay tròn 5 giây rồi báo lỗi... / Không thấy chuyển trang)
3. Dòng thông báo lỗi màu đỏ trong F12 Console: 
   (Dán đoạn chữ đỏ trong tab Console vào đây)
4. Trạng thái 2 cửa sổ dòng lệnh:
   - Cửa sổ cổng 8001: (Đang mở / Đã bị tắt / Có báo lỗi gì không)
   - Cửa sổ cổng 5059: (Đang mở / Đã bị tắt / Có báo lỗi gì không)
```
