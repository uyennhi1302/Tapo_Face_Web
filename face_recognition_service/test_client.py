import os
import sys
import json
import requests

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEST_DIR = os.path.join(BASE_DIR, "Camera", "Test")
API_URL = "http://127.0.0.1:8001/recognize"

def test_single_image(image_path=None):
    # Nếu không chỉ định ảnh, tự động chọn 1 ảnh mẫu từ thư mục Test
    if image_path is None or not os.path.exists(image_path):
        sample_person = "P_001"
        person_dir = os.path.join(TEST_DIR, sample_person)
        if not os.path.exists(person_dir):
            # Lấy danh tính đầu tiên có sẵn
            subdirs = [d for d in os.listdir(TEST_DIR) if os.path.isdir(os.path.join(TEST_DIR, d))]
            if not subdirs:
                print("[ERROR] Không tìm thấy ảnh nào trong thư mục Test!")
                return
            sample_person = subdirs[0]
            person_dir = os.path.join(TEST_DIR, sample_person)

        files = [f for f in os.listdir(person_dir) if f.lower().endswith((".jpg", ".jpeg", ".png", ".bmp"))]
        if not files:
            print(f"[ERROR] Thư mục {person_dir} không có ảnh hợp lệ!")
            return
        image_path = os.path.join(person_dir, files[0])

    print("=" * 70)
    print("🧪 [CLIENT TEST] GỬI ẢNH KIỂM THỬ ĐẾN FASTAPI SERVICE")
    print("=" * 70)
    print(f"• Đường dẫn ảnh : {image_path}")
    print(f"• Tên file      : {os.path.basename(image_path)}")
    print(f"• Endpoint API  : {API_URL}")
    print("-" * 70)

    try:
        with open(image_path, "rb") as f:
            files = {"file": (os.path.basename(image_path), f, "image/jpeg")}
            response = requests.post(API_URL, files=files, params={"threshold": 0.48}, timeout=10)

        print(f"• Mã trạng thái HTTP : {response.status_code}")
        print("• Kết quả JSON trả về:")
        print(json.dumps(response.json(), ensure_ascii=False, indent=2))
        print("=" * 70)

        data = response.json()
        if data.get("success"):
            print(f"✅ KẾT QUẢ: Nhận diện thành công danh tính '{data['person_name']}' với độ tin cậy {data['confidence_percent']}")
        else:
            print(f"⚠️ KẾT QUẢ: Không nhận diện được hoặc chưa đạt ngưỡng: {data.get('message')}")
        print("=" * 70)

    except requests.exceptions.ConnectionError:
        print(f"[ERROR] Không thể kết nối tới server tại {API_URL}.")
        print("Vui lòng đảm bảo API đang chạy ở cổng 8001!")
    except Exception as e:
        print(f"[ERROR] Lỗi khi gửi request: {e}")


if __name__ == "__main__":
    img = sys.argv[1] if len(sys.argv) > 1 else None
    test_single_image(img)
