import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls


def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def set_cell_margins(cell, top=100, bottom=100, left=140, right=140):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)


def create_report():
    doc = docx.Document()

    for section in doc.sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1.2)
        section.right_margin = Inches(1)

    style_normal = doc.styles["Normal"]
    font = style_normal.font
    font.name = "Times New Roman"
    font.size = Pt(13)
    font.color.rgb = RGBColor(0x22, 0x22, 0x22)
    style_normal.paragraph_format.line_spacing = 1.3
    style_normal.paragraph_format.space_after = Pt(6)

    NAVY = RGBColor(16, 46, 86)
    BLUE = RGBColor(24, 91, 192)
    DARK = RGBColor(40, 40, 40)

    def add_h1(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(8)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        r.font.size = Pt(16)
        r.font.bold = True
        r.font.color.rgb = NAVY

    def add_h2(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        r.font.size = Pt(14)
        r.font.bold = True
        r.font.color.rgb = BLUE

    def add_h3(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        r.font.size = Pt(13)
        r.font.bold = True
        r.font.color.rgb = DARK

    def add_code_block(text):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.3)
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(6)
        r = p.add_run(text)
        r.font.name = "Consolas"
        r.font.size = Pt(10)
        r.font.color.rgb = RGBColor(20, 40, 70)

    def add_styled_table(headers, rows):
        table = doc.add_table(rows=len(rows) + 1, cols=len(headers))
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.style = "Table Grid"
        for idx, h in enumerate(headers):
            cell = table.rows[0].cells[idx]
            cell.text = h
            set_cell_background(cell, "EAF2FF")
            set_cell_margins(cell, 90, 90, 110, 110)
            p = cell.paragraphs[0]
            if p.runs:
                p.runs[0].font.bold = True
                p.runs[0].font.size = Pt(12)
                p.runs[0].font.color.rgb = NAVY
        for r_idx, row_data in enumerate(rows, 1):
            for c_idx, val in enumerate(row_data):
                cell = table.rows[r_idx].cells[c_idx]
                cell.text = str(val)
                set_cell_margins(cell, 80, 80, 110, 110)
                for p in cell.paragraphs:
                    for run in p.runs:
                        run.font.size = Pt(12)
        doc.add_paragraph()

    # ==========================================
    # TRANG BÌA
    # ==========================================
    p_univ = doc.add_paragraph()
    p_univ.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p_univ.add_run("BỘ GIÁO DỤC VÀ ĐÀO TẠO\nTRƯỜNG ĐẠI HỌC ..........................................\nKHOA CÔNG NGHỆ THÔNG TIN\n")
    r.font.size = Pt(13)
    r.font.bold = True
    r.font.color.rgb = NAVY

    p_line = doc.add_paragraph()
    p_line.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p_line.add_run("--------------------***--------------------\n\n\n")
    r.font.size = Pt(13)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p_title.add_run("BÁO CÁO ĐỒ ÁN TỐT NGHIỆP\n\n")
    r.font.size = Pt(17)
    r.font.bold = True
    r.font.color.rgb = BLUE

    r_title = p_title.add_run(
        "NGHIÊN CỨU VÀ XÂY DỰNG HỆ THỐNG ĐIỂM DANH NHÂN VIÊN TỰ ĐỘNG "
        "BẰNG NHẬN DIỆN KHUÔN MẶT QUA CAMERA IP VÀ DEEP LEARNING\n\n\n"
    )
    r_title.font.size = Pt(17)
    r_title.font.bold = True
    r_title.font.color.rgb = NAVY

    p_info = doc.add_paragraph()
    p_info.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_info.paragraph_format.left_indent = Inches(1.2)
    for line in [
        "Ngành:\t\t\tCông nghệ thông tin\n",
        "Sinh viên thực hiện:\t..................................................\n",
        "Mã sinh viên:\t\t..................................................\n",
        "Giảng viên hướng dẫn:\t..................................................\n",
        "Công nghệ sử dụng:\tPython 3.11, InsightFace, FastAPI, Flask, SQLite\n",
        "Thiết bị tích hợp:\tCamera IP TP-Link Tapo (RTSP)\n\n\n",
    ]:
        r = p_info.add_run(line)
        r.font.size = Pt(13)

    p_date = doc.add_paragraph()
    p_date.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p_date.add_run("Năm 2026")
    r.font.size = Pt(13)
    r.font.italic = True

    doc.add_page_break()

    # ==========================================
    # MỤC LỤC TÓM TẮT
    # ==========================================
    add_h1("MỤC LỤC")
    doc.add_paragraph(
        "CHƯƠNG 1: TỔNG QUAN ĐỀ TÀI\n"
        "   1.1. Giới thiệu về đề tài\n"
        "   1.2. Đặt vấn đề\n"
        "   1.3. Lý do chọn đề tài\n"
        "   1.4. Mục tiêu và phạm vi đề tài\n\n"
        "CHƯƠNG 2: NGHIÊN CỨU CÔNG NGHỆ, CÔNG CỤ VÀ CÁCH CÀI ĐẶT\n"
        "   2.1. Công nghệ AI và Thị giác máy tính sử dụng\n"
        "   2.2. Công cụ, ngôn ngữ và Framework phát triển\n"
        "   2.3. Cách cài đặt công nghệ để sử dụng trong quá trình viết code\n\n"
        "CHƯƠNG 3: PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG\n"
        "   3.1. Phân tích yêu cầu hệ thống\n"
        "   3.2. Thiết kế kiến trúc hệ thống\n"
        "   3.3. Thiết kế Cơ sở dữ liệu (Database)\n"
        "   3.4. Thiết kế giao diện và các trang chức năng\n\n"
        "CHƯƠNG 4: KẾT QUẢ THỰC NGHIỆM\n"
        "   4.1. Kết quả vận hành và giao diện thực tế\n"
        "   4.2. Thống kê kết quả đánh giá mô hình nhận diện\n"
        "   4.3. Kết quả kiểm thử tích hợp và cơ chế an toàn (Fail-safe)\n\n"
        "CHƯƠNG 5: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN\n"
        "   5.1. Những kết quả đã đạt được\n"
        "   5.2. Hạn chế còn tồn tại\n"
        "   5.3. Hướng phát triển trong tương lai"
    )
    doc.add_page_break()

    # ==========================================
    # CHƯƠNG 1
    # ==========================================
    add_h1("CHƯƠNG 1: TỔNG QUAN ĐỀ TÀI")

    add_h2("1.1. Giới thiệu về đề tài")
    doc.add_paragraph(
        "Trong bối cảnh chuyển đổi số hiện nay, việc tự động hóa công tác quản lý nhân sự và chấm công "
        "tại các doanh nghiệp, văn phòng là một nhu cầu thiết yếu. Đề tài \"Nghiên cứu và xây dựng hệ thống "
        "điểm danh nhân viên tự động bằng nhận diện khuôn mặt qua Camera IP và Deep Learning\" kết hợp các "
        "mô hình Học sâu (Deep Learning) trong Thị giác máy tính với hạ tầng Camera an ninh IP phổ thông "
        "(TP-Link Tapo) và nền tảng Web quản trị."
    )
    doc.add_paragraph(
        "Hệ thống thu nhận hình ảnh trực tiếp từ luồng camera giám sát hoặc ảnh tải lên, tự động phát hiện "
        "và trích xuất đặc trưng khuôn mặt, đối chiếu danh tính nhân viên, ghi nhận thời gian – vị trí điểm "
        "danh vào cơ sở dữ liệu và cung cấp giao diện web trực quan cho công tác quản lý, kiểm duyệt và thống kê."
    )

    add_h2("1.2. Đặt vấn đề")
    doc.add_paragraph(
        "Các phương thức điểm danh truyền thống hiện nay đang tồn tại nhiều bất cập:\n"
        "• Điểm danh thủ công / Sổ sách / Excel: Tốn thời gian tổng hợp, dễ sai sót khi nhập liệu và thiếu ảnh minh chứng.\n"
        "• Thẻ từ (RFID): Dễ quên, mất hoặc hỏng thẻ; không ngăn được tình trạng quẹt thẻ hộ.\n"
        "• Máy vân tay: Cần tiếp xúc vật lý trực tiếp, dễ nhận lỗi khi tay ướt hoặc mờ vân tay, tiềm ẩn mất vệ sinh và gây ùn tắc giờ cao điểm.\n"
        "• Thiết bị chuyên dụng đắt đỏ: Máy chấm công khuôn mặt thương mại thường có chi phí cao, phần mềm đóng kín, khó tùy biến."
    )

    add_h2("1.3. Lý do chọn đề tài")
    doc.add_paragraph(
        "1. Trải nghiệm không tiếp xúc (Contactless): Nhân viên chỉ cần đi qua vùng quan sát của camera hoặc gửi ảnh xác thực mà không cần chạm tay vào thiết bị.\n"
        "2. Tận dụng hạ tầng Camera IP có sẵn: Khai thác trực tiếp luồng RTSP từ camera an ninh Tapo giúp tiết kiệm chi phí đầu tư thiết bị mới.\n"
        "3. Tính chính xác và minh bạch cao: Ngăn chặn chấm công hộ và lưu kèm ảnh minh chứng cho từng lượt ghi nhận.\n"
        "4. Giải quyết bài toán tích hợp thực tế: Tách dịch vụ AI nhận diện khuôn mặt sang API độc lập (FastAPI) để tích hợp an toàn vào Web Flask sẵn có mà không gây xung đột thư viện và có cơ chế chịu lỗi (Fail-safe)."
    )

    add_h2("1.4. Mục tiêu và phạm vi đề tài")
    doc.add_paragraph(
        "• Mục tiêu: Nghiên cứu mô hình RetinaFace + ArcFace (InsightFace); xây dựng AI Service độc lập bằng FastAPI (cổng 8001); tích hợp với Web quản lý Flask (cổng 5059) kết nối Camera IP Tapo qua RTSP và SQLite.\n"
        "• Phạm vi: Thử nghiệm thực tế với 10 nhân viên (P_001 đến P_010), 52 ảnh mẫu (Train), 366 ảnh kiểm thử (Test), giám sát 2 camera (Phòng 1 và Phòng 2) chạy hoàn toàn trên CPU."
    )

    doc.add_page_break()

    # ==========================================
    # CHƯƠNG 2
    # ==========================================
    add_h1("CHƯƠNG 2: NGHIÊN CỨU CÔNG NGHỆ, CÔNG CỤ VÀ CÁCH CÀI ĐẶT")

    add_h2("2.1. Công nghệ AI và Thị giác máy tính sử dụng")
    add_h3("2.1.1. InsightFace và gói mô hình buffalo_l")
    doc.add_paragraph(
        "InsightFace là bộ thư viện mã nguồn mở hàng đầu về phân tích khuôn mặt. Hệ thống sử dụng gói mô hình buffalo_l dưới định dạng ONNX gồm:\n"
        "• RetinaFace (det_10g.onnx): Phát hiện vị trí khuôn mặt và 5 điểm mốc (Landmarks) để căn chỉnh chuẩn hóa góc mặt. Trong dịch vụ AI (api.py, recognizer.py), cấu hình det_size=(320, 320) và det_thresh=0.30 giúp phát hiện tốt khuôn mặt từ khung hình camera.\n"
        "• ArcFace (w600k_r50.onnx): Mạng ResNet-50 sử dụng hàm mất mát Additive Angular Margin Loss, biến đổi mỗi khuôn mặt thành vector đặc trưng 512 chiều chuẩn hóa L2 (||v|| = 1)."
    )

    add_h3("2.1.2. Kỹ thuật biểu diễn danh tính và So khớp vector")
    doc.add_paragraph(
        "• Trong Dịch vụ AI (recognizer.py / api.py): Áp dụng thuật toán Centroid Moving Average chuẩn hóa L2 để gộp nhiều ảnh mẫu của một nhân viên thành một vector tâm cụm đại diện duy nhất:\n"
        "  C_new = (n * C_old + v) / ||n * C_old + v||_2\n"
        "  Khi nhận diện, độ tương đồng Cosine được tính nhanh bằng tích vô hướng của vector truy vấn và ma trận Centroid. Ngưỡng quyết định mặc định ở API là 0.48 (48%) và trong config.json của Web là 0.50 (50%).\n"
        "• Trong hệ thống Web chính (app.py): Sử dụng thư viện FAISS (faiss.IndexFlatIP) để tìm kiếm tích vô hướng nhanh nhất trên các vector mẫu lưu trong SQLite."
    )

    add_h3("2.1.3. Xử lý ảnh và luồng Camera IP (OpenCV & RTSP)")
    doc.add_paragraph(
        "• OpenCV (cv2): Giải mã ảnh upload, vẽ khung nhãn nhận diện, mã hóa ảnh minh chứng JPEG và kết nối luồng camera qua FFMPEG.\n"
        "• RTSP over TCP: Kết nối camera Tapo qua cổng 554 theo URL rtsp://<user>:<pass>@<ip>:554/stream1 với biến môi trường OPENCV_FFMPEG_CAPTURE_OPTIONS='rtsp_transport;tcp' để luồng hình ổn định."
    )

    add_h2("2.2. Công cụ, ngôn ngữ và Framework phát triển")
    doc.add_paragraph(
        "• Ngôn ngữ lập trình: Python 3.11.9.\n"
        "• Web Framework: Flask (>=3.0,<4) chạy ở cổng 5059.\n"
        "• API Framework: FastAPI (>=0.110.0) và Uvicorn (>=0.28.0) chạy ở cổng 8001, tự động sinh Swagger UI (/docs).\n"
        "• Engine suy luận: ONNX Runtime (CPUExecutionProvider) chạy trên CPU.\n"
        "• Cơ sở dữ liệu: SQLite (chế độ WAL) tại data/attendance.db và tệp JSON/Pickle tại face_recognition_service/results/db_json/.\n"
        "• Công cụ viết code & thử nghiệm: Visual Studio Code (VS Code) trên Windows 11 và Google Colab (Nhan_Dien_InsightFace_Colab.ipynb) cho giai đoạn nghiên cứu thuật toán ban đầu."
    )

    add_h2("2.3. Cách cài đặt công nghệ để sử dụng trong quá trình viết code")
    doc.add_paragraph(
        "Để tránh xung đột phiên bản thư viện giữa Web Flask sẵn có và Dịch vụ AI FastAPI mới, đề tài tổ chức cô lập hai môi trường ảo (venv) tách biệt:"
    )
    add_h3("Bước 1: Cài đặt Python 3.11 và VS Code")
    doc.add_paragraph(
        "Cài đặt Python 3.11 (tích chọn Add python.exe to PATH) và Visual Studio Code. Kiểm tra phiên bản Python bằng lệnh:"
    )
    add_code_block("python --version")

    add_h3("Bước 2: Cài đặt môi trường ảo cho Hệ thống Web (.venv)")
    add_code_block(
        "cd f:\\Tapo_Face_Web\n"
        "python -m venv .venv\n"
        ".\\.venv\\Scripts\\Activate.ps1\n"
        "pip install --upgrade pip\n"
        "pip install -r requirements.txt\n"
        "pip install requests"
    )
    doc.add_paragraph(
        "File requirements.txt cài đặt: Flask, numpy, opencv-python, onnxruntime, insightface==0.7.3, faiss-cpu. "
        "Thư viện requests được cài thêm để web.py gọi HTTP API sang cổng 8001."
    )

    add_h3("Bước 3: Cài đặt môi trường ảo cho Dịch vụ AI (face_recognition_service\\.venv)")
    add_code_block(
        "cd f:\\Tapo_Face_Web\\face_recognition_service\n"
        "python -m venv .venv\n"
        ".\\.venv\\Scripts\\Activate.ps1\n"
        "pip install --upgrade pip\n"
        "pip install -r requirements.txt"
    )
    doc.add_paragraph(
        "File face_recognition_service/requirements.txt cài đặt: insightface>=0.7.3, onnxruntime>=1.15.0, "
        "opencv-python>=4.8.0, numpy, pillow, tqdm, tabulate, pandas, scikit-learn, fastapi>=0.110.0, "
        "uvicorn[standard]>=0.28.0, python-multipart>=0.0.9."
    )

    add_h3("Bước 4: Chuẩn bị mô hình và cấu hình config.json")
    doc.add_paragraph(
        "Đặt bộ trọng số buffalo_l (det_10g.onnx, w600k_r50.onnx, ...) tại face_recognition_service/models/models/buffalo_l/. "
        "Thiết lập file config.json tại thư mục gốc với các tham số: threshold (0.50), cooldown_seconds (60), "
        "face_api_url (http://127.0.0.1:8001/recognize) và thông tin IP/tài khoản RTSP của 2 camera."
    )

    add_h3("Bước 5: Chạy thử trong quá trình lập trình")
    add_code_block(
        "# Huấn luyện & đánh giá tập ảnh mẫu:\n"
        "face_recognition_service\\.venv\\Scripts\\python.exe face_recognition_service\\recognizer.py\n"
        "# Chạy Dịch vụ AI (cổng 8001):\n"
        "face_recognition_service\\.venv\\Scripts\\python.exe face_recognition_service\\api.py\n"
        "# Chạy Hệ thống Web (cổng 5059):\n"
        ".venv\\Scripts\\python.exe web.py\n"
        "# Hoặc chạy nhanh cả 2 dịch vụ bằng 1 chạm:\n"
        "start_all.bat"
    )

    doc.add_page_break()

    # ==========================================
    # CHƯƠNG 3
    # ==========================================
    add_h1("CHƯƠNG 3: PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG")

    add_h2("3.1. Phân tích yêu cầu hệ thống")
    add_h3("3.1.1. Yêu cầu chức năng")
    doc.add_paragraph(
        "1. Quản trị tài khoản và phân quyền: Khởi tạo Admin đầu tiên (/setup), đăng nhập/đăng xuất, phân quyền Admin (quản lý tài khoản tại /tai-khoan) và Quản lý.\n"
        "2. Giám sát Camera & Chấm công (/giam-sat): Bật 2 camera RTSP (Phòng 1, Phòng 2), chọn chế độ Tự động (auto) hoặc Có người kiểm soát (review), chấm công bằng ảnh qua AI Service (/cham-cong-face).\n"
        "3. Quản lý nhân viên & Đăng ký khuôn mặt (/nhan-vien): Thêm nhân viên (Mã, Họ tên, Chức vụ, Bộ phận, SĐT) kèm upload ảnh hoặc chụp trực tiếp từ khung hình camera; sửa, xóa, bổ sung ảnh (/faces) và tìm kiếm không dấu.\n"
        "4. Lịch sử, Vị trí, Thống kê & Đánh giá: Xem 100 lượt gần nhất (/lich-su), xem ảnh minh chứng, duyệt/từ chối lượt Chờ duyệt, xuất CSV (/export.csv), xem vị trí gần nhất (/vi-tri), thống kê theo phòng (/thong-ke), đánh giá tập ảnh kiểm thử (/danh-gia)."
    )

    add_h3("3.1.2. Yêu cầu phi chức năng")
    doc.add_paragraph(
        "• Cơ chế an toàn Fail-safe: Tuyến /cham-cong-face đặt timeout=3.5s và bắt lỗi ConnectionError/Timeout. Nếu AI Service cổng 8001 tắt, Web vẫn chạy ổn định 100% và hiển thị cảnh báo lịch sự.\n"
        "• Bảo mật: Băm mật khẩu bằng Werkzeug, kiểm tra CSRF Token trên toàn bộ POST form, lọc ký tự đầu chống CSV Injection khi xuất Excel, ẩn thông tin đăng nhập RTSP trong thông báo lỗi.\n"
        "• Hiệu năng & Chống trùng lặp: Thời gian nhận diện < 0.5s/ảnh trên CPU; cooldown_seconds=60 giây tránh ghi nhận trùng lặp liên tục cùng một phòng."
    )

    add_h2("3.2. Thiết kế kiến trúc hệ thống")
    doc.add_paragraph(
        "Hệ thống tách biệt giữa Web Server Flask (cổng 5059 – xử lý nghiệp vụ, giao diện, SQLite, luồng RTSP) "
        "và AI Recognition Service FastAPI (cổng 8001 – xử lý InsightFace trên RAM). Hai thành phần giao tiếp qua "
        "HTTP POST multipart/form-data tới http://127.0.0.1:8001/recognize."
    )

    add_h2("3.3. Thiết kế Cơ sở dữ liệu (Database)")
    add_h3("3.3.1. Cơ sở dữ liệu SQLite (data/attendance.db)")
    add_styled_table(
        ["Tên bảng", "Các cột & Kiểu dữ liệu", "Khóa / Ràng buộc & Vai trò"],
        [
            ["users", "id (INTEGER), username (TEXT), password (TEXT), role (TEXT)", "id PK, username UNIQUE. Tài khoản đăng nhập & phân quyền (Admin/Quản lý)."],
            ["employees", "code (TEXT), name (TEXT), position (TEXT), department (TEXT), phone (TEXT)", "code PK. Hồ sơ nhân viên (mã, họ tên, chức vụ, bộ phận, SĐT)."],
            ["faces", "id (INTEGER), code (TEXT), vector (BLOB), photo (BLOB)", "id PK, code FK -> employees(code) ON DELETE CASCADE. Vector & ảnh mẫu."],
            ["attendance", "id (INTEGER), code (TEXT), name (TEXT), room (TEXT), stamp (INTEGER), score (REAL), state (TEXT), photo (BLOB)", "id PK, Index attendance_lookup(code, room, stamp). Lịch sử điểm danh & minh chứng."],
            ["settings", "k (TEXT), v (TEXT)", "k PK. Lưu cấu hình hệ thống (mode = 'auto' hoặc 'review')."],
        ],
    )

    add_h3("3.3.2. Kho dữ liệu Vector của AI Service (face_recognition_service/results/db_json/)")
    doc.add_paragraph(
        "• db_persons.json: Lưu metadata danh tính (person_id, created_at, updated_at, sample_count, sample_images, avatar_image).\n"
        "• db_images.json: Lưu thông tin từng ảnh đã train (image_id, filepath, person_id, det_score, bbox, timestamp).\n"
        "• db_centroids.pkl: Lưu từ điển vector Centroid 512-D float32 chuẩn hóa L2 cho toàn bộ danh tính."
    )

    add_h2("3.4. Thiết kế giao diện và các trang chức năng")
    doc.add_paragraph(
        "Giao diện sử dụng tông màu xanh Navy (#102e56) và xanh dương (#185bc0), bố cục đáp ứng nhiều kích thước màn hình:\n"
        "• /setup & /login: Đăng ký Admin đầu tiên và đăng nhập.\n"
        "• /giam-sat: Bật 2 camera RTSP, đổi chế độ điểm danh, khung 'Chấm công bằng khuôn mặt (AI Service)'.\n"
        "• /nhan-vien: Thêm mới/sửa/xóa nhân viên, chụp ảnh từ camera, bổ sung ảnh mẫu và tìm kiếm.\n"
        "• /lich-su, /vi-tri, /thong-ke: Tự làm mới mỗi 5 giây bằng Fetch API, duyệt lượt chờ duyệt, xem ảnh minh chứng và xuất CSV.\n"
        "• /danh-gia & /tai-khoan: Kiểm thử độ chính xác nhận diện và quản lý phân quyền (Admin)."
    )

    doc.add_page_break()

    # ==========================================
    # CHƯƠNG 4
    # ==========================================
    add_h1("CHƯƠNG 4: KẾT QUẢ THỰC NGHIỆM")

    add_h2("4.1. Kết quả vận hành và giao diện thực tế")
    doc.add_paragraph(
        "Hệ thống khởi chạy đồng bộ qua start_all.bat trên Windows 11:\n"
        "• Dịch vụ AI FastAPI (cổng 8001) nạp thành công mô hình buffalo_l và ma trận 10 danh tính; cung cấp GET /, GET /health, POST /recognize và tài liệu Swagger UI (/docs).\n"
        "• Web Quản trị Flask (cổng 5059) chạy đầy đủ 7 tab chức năng; kết nối thành công luồng RTSP Camera Tapo thực tế (192.168.1.46 và 192.168.1.48); chấm công qua ảnh ghi nhận thành công vào attendance.db và hiển thị ở trang /lich-su kèm xuất file diem_danh.csv."
    )

    add_h2("4.2. Thống kê kết quả đánh giá mô hình nhận diện")
    doc.add_paragraph(
        "Kết quả đánh giá tự động bằng recognizer.py trên 10 nhân viên (P_001 đến P_010), 52 ảnh Train và 366 ảnh Test thực tế "
        "(threshold=0.48, det_size=(320, 320), det_thresh=0.30):"
    )
    add_styled_table(
        ["Chỉ số đánh giá", "Giá trị", "Tỷ lệ / Ý nghĩa"],
        [
            ["Tổng số ảnh kiểm thử (Test)", "366 ảnh", "Tập ảnh thực tế từ 10 nhân viên"],
            ["Nhận diện ĐÚNG danh tính", "331 ảnh", "90.44% (Accuracy)"],
            ["Dưới ngưỡng an toàn (< 48%)", "34 ảnh", "9.29% (Trả về UNKNOWN)"],
            ["Nhận nhầm người khác (Impostor)", "0 ảnh", "0.00% (Tuyệt đối không nhận nhầm)"],
            ["Không phát hiện mặt (NO_FACE)", "1 ảnh", "0.27%"],
            ["Độ tương đồng chính chủ TB", "64.03%", "Mean Genuine Similarity = 0.6403"],
            ["Độ tương đồng người khác TB", "12.33%", "Mean Impostor Similarity = 0.1233"],
            ["Khoảng cách biên (Safety Margin)", "51.70%", "Phân tách rõ nét giữa chính chủ và người lạ"],
            ["Thời gian xử lý (CPU)", "61.7 giây", "~0.169 giây/ảnh"],
        ],
    )

    add_styled_table(
        ["Mã NV", "Ảnh Train", "Ảnh Test", "Đúng", "Dưới ngưỡng", "NO_FACE", "Tương đồng TB", "Tỷ lệ đúng"],
        [
            ["P_001", "6", "13", "13", "0", "0", "75.28%", "100.0%"],
            ["P_002", "2", "3", "2", "0", "1", "63.86%", "66.7%"],
            ["P_003", "7", "22", "21", "1", "0", "75.20%", "95.5%"],
            ["P_004", "5", "19", "11", "8", "0", "54.51%", "57.9%"],
            ["P_005", "5", "144", "126", "18", "0", "54.50%", "87.5%"],
            ["P_006", "5", "31", "31", "0", "0", "74.55%", "100.0%"],
            ["P_007", "5", "51", "47", "4", "0", "62.23%", "92.2%"],
            ["P_008", "6", "73", "70", "3", "0", "74.83%", "95.9%"],
            ["P_009", "5", "5", "5", "0", "0", "76.44%", "100.0%"],
            ["P_010", "6", "5", "5", "0", "0", "71.71%", "100.0%"],
        ],
    )

    add_h2("4.3. Kết quả kiểm thử tích hợp và cơ chế an toàn (Fail-safe)")
    doc.add_paragraph(
        "• Kịch bản bật cả cổng 8001 và 5059: Ảnh hợp lệ được nhận diện và lưu vào bảng attendance; ảnh phong cảnh/không mặt trả về NO_FACE; ảnh người lạ dưới 48% bị từ chối.\n"
        "• Kịch bản tắt cổng 8001: Khi bấm 'Chấm công ngay', Web không bị treo hay báo lỗi 500 mà thông báo: 'Dịch vụ AI nhận diện khuôn mặt (cổng 8001) hiện chưa bật. Vui lòng khởi động API service để sử dụng tính năng này.' Toàn bộ chức năng cũ vẫn hoạt động bình thường."
    )

    doc.add_page_break()

    # ==========================================
    # CHƯƠNG 5
    # ==========================================
    add_h1("CHƯƠNG 5: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN")

    add_h2("5.1. Những kết quả đã đạt được")
    doc.add_paragraph(
        "1. Làm chủ quy trình nhận diện khuôn mặt bằng Deep Learning (InsightFace – RetinaFace + ArcFace) từ môi trường nghiên cứu Colab sang mã nguồn Python chạy cục bộ trên CPU.\n"
        "2. Xây dựng thành công AI Service độc lập bằng FastAPI (cổng 8001), đạt độ chính xác 90.44% trên 366 ảnh test thực tế, 0% nhận nhầm người khác, tốc độ ~0.169 giây/ảnh.\n"
        "3. Tích hợp thành công vào hệ thống Web quản lý điểm danh Flask (cổng 5059) kết nối Camera IP Tapo qua RTSP với đầy đủ chức năng nhân sự, lịch sử, vị trí, thống kê, duyệt điểm danh và xuất CSV.\n"
        "4. Thiết kế cô lập 2 môi trường ảo (.venv), bảo vệ Fail-safe và đóng gói chạy nhanh 1 chạm (start_all.bat)."
    )

    add_h2("5.2. Hạn chế còn tồn tại")
    doc.add_paragraph(
        "• Chưa đồng bộ tự động kho vector giữa Web SQLite/FAISS (phục vụ luồng RTSP trực tiếp trong app.py) và kho Centroid db_centroids.pkl của AI Service cổng 8001.\n"
        "• Chưa có tính năng chống giả mạo khuôn mặt (Anti-Spoofing / Liveness Detection) để phân biệt người thật với ảnh in hoặc màn hình điện thoại.\n"
        "• Dữ liệu thử nghiệm mới dừng ở quy mô 10 nhân viên; độ tương đồng giảm khi đối tượng quay góc quá nghiêng hoặc ngược sáng gắt."
    )

    add_h2("5.3. Hướng phát triển trong tương lai")
    doc.add_paragraph(
        "1. Đồng bộ hóa kho vector và luồng RTSP về một AI Engine duy nhất: Bổ sung endpoint đăng ký/xóa mẫu trên FastAPI để tự động cập nhật ngay khi thao tác ở trang Nhân viên.\n"
        "2. Tích hợp chống giả mạo khuôn mặt (Liveness Detection / Anti-Spoofing) để nâng cao tính bảo mật.\n"
        "3. Tích hợp thông báo tự động qua Telegram Bot / Zalo OA và xây dựng ứng dụng di động cho nhân viên tự tra cứu lịch sử chấm công.\n"
        "4. Nâng cấp hỗ trợ suy luận GPU (CUDA/TensorRT) và kiến trúc xử lý bất đồng bộ khi mở rộng số lượng camera lớn."
    )

    doc.save(r"f:\Tapo_Face_Web\BAO_CAO_DE_TAI.docx")
    print("Report docx regenerated successfully!")


if __name__ == "__main__":
    create_report()
