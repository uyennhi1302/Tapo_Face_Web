import os
import sys
import json
import pickle
import time
import datetime
import numpy as np
import cv2
from PIL import Image
from tabulate import tabulate
from tqdm import tqdm

from insightface.app import FaceAnalysis

# ==============================================================================
# 1. TIỆN ÍCH ĐỌC ẢNH AN TOÀN TRÊN WINDOWS (HỖ TRỢ ĐƯỜNG DẪN UTF-8/TIẾNG VIỆT)
# ==============================================================================
def read_image_safe(img_path):
    """
    Đọc ảnh an toàn trên Windows bằng np.fromfile + cv2.imdecode
    để không bị lỗi với đường dẫn tiếng Việt / non-ASCII, fallback sang PIL.
    """
    try:
        data = np.fromfile(img_path, dtype=np.uint8)
        if len(data) > 0:
            img = cv2.imdecode(data, cv2.IMREAD_COLOR)
            if img is not None:
                return img
    except Exception:
        pass

    try:
        pil_img = Image.open(img_path).convert("RGB")
        return cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
    except Exception as e:
        print(f"[ERROR] Không đọc được ảnh {img_path}: {e}")
        return None


# ==============================================================================
# 2. CƠ SỞ DỮ LIỆU JSON & CENTROID MOVING AVERAGE
# ==============================================================================
class FaceJSONDatabase:
    """Lớp quản lý Cơ sở dữ liệu JSON và Centroid trung bình động."""
    def __init__(self, db_dir):
        self.db_dir = db_dir
        os.makedirs(db_dir, exist_ok=True)

        self.persons_path = os.path.join(db_dir, "db_persons.json")
        self.images_path = os.path.join(db_dir, "db_images.json")
        self.centroids_path = os.path.join(db_dir, "db_centroids.pkl")

        self.persons = {}
        self.images = {}
        self.centroids = {}  # person_id -> np.ndarray (512,)

        self.load()

    def clear(self):
        """Xóa trắng CSDL để học lại từ đầu."""
        self.persons = {}
        self.images = {}
        self.centroids = {}

    def load(self):
        if os.path.exists(self.persons_path):
            with open(self.persons_path, "r", encoding="utf-8") as f:
                self.persons = json.load(f)
        if os.path.exists(self.images_path):
            with open(self.images_path, "r", encoding="utf-8") as f:
                self.images = json.load(f)
        if os.path.exists(self.centroids_path):
            with open(self.centroids_path, "rb") as f:
                self.centroids = pickle.load(f)

    def save(self):
        with open(self.persons_path, "w", encoding="utf-8") as f:
            json.dump(self.persons, f, ensure_ascii=False, indent=2)
        with open(self.images_path, "w", encoding="utf-8") as f:
            json.dump(self.images, f, ensure_ascii=False, indent=2)
        with open(self.centroids_path, "wb") as f:
            pickle.dump(self.centroids, f)

    def register_or_update(self, person_id, embedding, image_path, bbox=None, det_score=0.0):
        """Cập nhật Centroid bằng thuật toán Online Moving Average có chuẩn hóa L2."""
        vec = np.array(embedding, dtype=np.float32)
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm

        now_str = datetime.datetime.now().isoformat()

        if person_id not in self.persons:
            self.persons[person_id] = {
                "person_id": person_id,
                "created_at": now_str,
                "updated_at": now_str,
                "sample_count": 1,
                "sample_images": [image_path],
                "avatar_image": image_path
            }
            self.centroids[person_id] = vec
        else:
            p_data = self.persons[person_id]
            n = p_data["sample_count"]
            old_cent = self.centroids[person_id]
            # C_new = (n * C_old + vec) / (n + 1)
            new_cent = (n * old_cent + vec) / (n + 1)
            new_norm = np.linalg.norm(new_cent)
            if new_norm > 0:
                new_cent = new_cent / new_norm

            self.centroids[person_id] = new_cent.astype(np.float32)
            p_data["sample_count"] = n + 1
            p_data["updated_at"] = now_str
            if image_path not in p_data["sample_images"]:
                p_data["sample_images"].append(image_path)

        img_id = os.path.basename(image_path)
        self.images[img_id] = {
            "image_id": img_id,
            "filepath": image_path,
            "person_id": person_id,
            "det_score": float(det_score),
            "bbox": [float(x) for x in bbox] if bbox is not None else [],
            "timestamp": now_str
        }


# ==============================================================================
# 3. TÌM KIẾM VECTOR COSINE SIMILARITY (NUMPY / FAISS EQUIVALENT)
# ==============================================================================
class CentroidSearchEngine:
    """
    Tìm kiếm độ tương đồng Cosine Similarity trên các vector Centroid đã chuẩn hóa L2.
    Độ chính xác và kết quả toán học tương đương 100% với FAISS IndexFlatIP.
    """
    def __init__(self):
        self.person_ids = []
        self.matrix = None  # (N, 512)

    def build_index(self, centroids_dict):
        self.person_ids = sorted(list(centroids_dict.keys()))
        if not self.person_ids:
            self.matrix = None
            return

        vectors = [centroids_dict[pid] for pid in self.person_ids]
        mat = np.array(vectors, dtype=np.float32)
        norms = np.linalg.norm(mat, axis=1, keepdims=True)
        norms[norms == 0] = 1e-12
        self.matrix = mat / norms

    def search(self, query_vector, top_k=5):
        if self.matrix is None or len(self.person_ids) == 0:
            return []

        q = np.array(query_vector, dtype=np.float32).flatten()
        q_norm = np.linalg.norm(q)
        if q_norm > 0:
            q = q / q_norm

        sims = np.dot(self.matrix, q)
        k = min(top_k, len(self.person_ids))

        top_indices = np.argsort(sims)[::-1][:k]

        results = []
        for idx in top_indices:
            results.append({
                "person_id": self.person_ids[idx],
                "similarity": float(sims[idx])
            })
        return results


# ==============================================================================
# 4. SERVICE NHẬN DIỆN INSIGHTFACE ĐỘC LẬP
# ==============================================================================
class FaceRecognitionPipeline:
    def __init__(self, base_dir=None, model_name="buffalo_l", det_size=(320, 320), det_thresh=0.30):
        if base_dir is None:
            self.base_dir = os.path.dirname(os.path.abspath(__file__))
        else:
            self.base_dir = base_dir

        self.models_dir = os.path.join(self.base_dir, "models")
        self.results_dir = os.path.join(self.base_dir, "results")
        self.db_dir = os.path.join(self.results_dir, "db_json")

        os.makedirs(self.models_dir, exist_ok=True)
        os.makedirs(self.results_dir, exist_ok=True)
        os.makedirs(self.db_dir, exist_ok=True)

        print("=" * 70)
        print("🧠 [KHỞI TẠO] INSIGHTFACE FACE RECOGNITION SERVICE")
        print("=" * 70)
        print(f"• Thư mục gốc      : {self.base_dir}")
        print(f"• Thư mục Model    : {self.models_dir}")
        print(f"• Thư mục Kết quả  : {self.results_dir}")
        print(f"• Model áp dụng    : {model_name}")
        print(f"• Kích thước dò mặt: {det_size}")
        print(f"• Ngưỡng phát hiện : {det_thresh}")

        self.app = FaceAnalysis(name=model_name, root=self.models_dir, providers=["CPUExecutionProvider"])
        self.app.prepare(ctx_id=-1, det_size=det_size, det_thresh=det_thresh)

        self.db = FaceJSONDatabase(db_dir=self.db_dir)
        self.search_engine = CentroidSearchEngine()
        if self.db.centroids:
            self.search_engine.build_index(self.db.centroids)

        print("✅ Khởi tạo InsightFace thành công!\n")

    def train(self, train_dir, reset=True):
        """Quét dữ liệu mẫu từ train_dir và xây dựng tâm cụm (Centroid) cho từng danh tính."""
        if not os.path.exists(train_dir):
            raise FileNotFoundError(f"Không tìm thấy thư mục Train: {train_dir}")

        if reset:
            self.db.clear()

        identities = sorted([d for d in os.listdir(train_dir) if os.path.isdir(os.path.join(train_dir, d))])
        print("=" * 70)
        print(f"🚀 [BƯỚC 1: HỌC TẬP MẪU - TRAIN] Bắt đầu học cho {len(identities)} danh tính...")
        print("=" * 70)

        t0 = time.time()
        total_images = 0
        success_faces = 0

        for person_name in tqdm(identities, desc="Học tập Train"):
            p_folder = os.path.join(train_dir, person_name)
            img_files = sorted([f for f in os.listdir(p_folder) if f.lower().endswith((".jpg", ".jpeg", ".png", ".bmp"))])

            for img_name in img_files:
                img_path = os.path.join(p_folder, img_name)
                img_bgr = read_image_safe(img_path)
                if img_bgr is None:
                    continue

                total_images += 1
                faces = self.app.get(img_bgr)
                if len(faces) == 0:
                    continue

                best_face = max(faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]) * f.det_score)

                self.db.register_or_update(
                    person_id=person_name,
                    embedding=best_face.embedding,
                    image_path=img_path,
                    bbox=best_face.bbox,
                    det_score=best_face.det_score
                )
                success_faces += 1

        self.db.save()
        self.search_engine.build_index(self.db.centroids)
        elapsed = time.time() - t0

        print(f"\n✅ Đã hoàn tất học tập Train trong {elapsed:.2f}s!")
        print(f"  • Tổng số ảnh quét  : {total_images}")
        print(f"  • Số khuôn mặt nạp  : {success_faces}")
        print(f"  • Số danh tính CSDL : {len(self.db.persons)} / {len(identities)} người\n")

        summary_rows = []
        for pid in sorted(self.db.persons.keys()):
            p_info = self.db.persons[pid]
            summary_rows.append([
                pid,
                p_info["sample_count"],
                os.path.basename(p_info["avatar_image"]),
                "512-D L2 Normalized",
                p_info["updated_at"][:19]
            ])
        print(tabulate(summary_rows, headers=["Danh tính", "Số ảnh Train", "Ảnh đại diện", "Kiểu vector", "Thời gian"], tablefmt="grid"))
        print("\n")

    def test(self, test_dir, threshold=0.48):
        """Chạy thử nhận diện trên toàn bộ ảnh trong thư mục test_dir và in kết quả chi tiết."""
        if not os.path.exists(test_dir):
            raise FileNotFoundError(f"Không tìm thấy thư mục Test: {test_dir}")

        identities = sorted([d for d in os.listdir(test_dir) if os.path.isdir(os.path.join(test_dir, d))])
        print("=" * 70)
        print(f"🔍 [BƯỚC 2: KIỂM THỬ NHẬN DIỆN - TEST] Đang chạy trên toàn bộ ảnh...")
        print(f"• Ngưỡng tương đồng (Threshold): {threshold*100:.1f}%")
        print("=" * 70)

        t0 = time.time()
        records = []
        correct_count = 0
        wrong_count = 0
        no_face_count = 0
        genuine_sims = []
        impostor_sims = []

        all_centroids = np.array([self.db.centroids[p] for p in self.db.centroids], dtype=np.float32)
        all_cent_ids = list(self.db.centroids.keys())

        for true_person in tqdm(identities, desc="Kiểm thử Test"):
            p_folder = os.path.join(test_dir, true_person)
            img_files = sorted([f for f in os.listdir(p_folder) if f.lower().endswith((".jpg", ".jpeg", ".png", ".bmp"))])

            for img_name in img_files:
                img_path = os.path.join(p_folder, img_name)
                img_bgr = read_image_safe(img_path)
                if img_bgr is None:
                    continue

                faces = self.app.get(img_bgr)
                if len(faces) == 0:
                    no_face_count += 1
                    records.append({
                        "file": f"{true_person}/{img_name}",
                        "true_person": true_person,
                        "pred_person": "NO_FACE",
                        "similarity": 0.0,
                        "status": "NO_FACE",
                        "is_correct": False
                    })
                    continue

                best_face = max(faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]) * f.det_score)
                feat = best_face.embedding.astype(np.float32)
                feat_norm = feat / np.linalg.norm(feat)

                search_res = self.search_engine.search(feat_norm, top_k=1)
                if search_res:
                    top1_pid = search_res[0]["person_id"]
                    top1_sim = search_res[0]["similarity"]
                else:
                    top1_pid = "UNKNOWN"
                    top1_sim = 0.0

                if len(all_centroids) > 0:
                    sims_all = np.dot(all_centroids, feat_norm)
                    for c_id, s_val in zip(all_cent_ids, sims_all):
                        if c_id == true_person:
                            genuine_sims.append(float(s_val))
                        else:
                            impostor_sims.append(float(s_val))

                is_correct = (top1_pid == true_person and top1_sim >= threshold)
                if is_correct:
                    correct_count += 1
                    status = "✅ CORRECT"
                elif top1_sim < threshold:
                    wrong_count += 1
                    status = f"⚠️ UNKNOWN (<{threshold*100:.0f}%)"
                else:
                    wrong_count += 1
                    status = f"❌ WRONG (nhầm sang {top1_pid})"

                records.append({
                    "file": f"{true_person}/{img_name}",
                    "true_person": true_person,
                    "pred_person": top1_pid,
                    "similarity": round(float(top1_sim), 4),
                    "status": status,
                    "is_correct": is_correct
                })

        elapsed = time.time() - t0
        total_test = len(records)
        accuracy = (correct_count / total_test * 100) if total_test > 0 else 0.0

        # In bảng kết quả chi tiết từng ảnh
        print("\n" + "=" * 90)
        print("📋 KẾT QUẢ NHẬN DIỆN CHI TIẾT TỪNG ẢNH TEST")
        print("=" * 90)
        table_rows = []
        for i, r in enumerate(records, 1):
            table_rows.append([
                i,
                r["file"],
                r["true_person"],
                r["pred_person"],
                f"{r['similarity']*100:.2f}%",
                r["status"]
            ])

        print(tabulate(table_rows, headers=["STT", "File ảnh", "Nhãn thật (True)", "Dự đoán (Pred)", "Độ tin cậy", "Trạng thái"], tablefmt="grid"))

        # In bảng tổng kết hiệu năng
        print("\n" + "=" * 70)
        print("🏆 BÁO CÁO TỔNG KẾT ĐỘ CHÍNH XÁC (EVALUATION SUMMARY)")
        print("=" * 70)
        mean_gen = np.mean(genuine_sims) if genuine_sims else 0.0
        mean_imp = np.mean(impostor_sims) if impostor_sims else 0.0

        summary_metrics = [
            ["Tổng số ảnh Test", f"{total_test} ảnh", "Toàn bộ tập Test"],
            ["Số ảnh nhận diện ĐÚNG", f"{correct_count} ảnh", f"Tỷ lệ {accuracy:.2f}%"],
            ["Số ảnh nhận diện SAI / UNKNOWN", f"{wrong_count} ảnh", f"Tỷ lệ {(wrong_count/total_test*100):.2f}%"],
            ["Số ảnh không tìm thấy mặt (NO_FACE)", f"{no_face_count} ảnh", f"Tỷ lệ {(no_face_count/total_test*100):.2f}%"],
            ["Độ chính xác (Accuracy)", f"{accuracy:.2f}%", f"Ngưỡng threshold >= {threshold*100:.1f}%"],
            ["Độ tương đồng Chính chủ (Genuine Mean)", f"{mean_gen*100:.2f}%", "Trung bình khi đúng người"],
            ["Độ tương đồng Người khác (Impostor Mean)", f"{mean_imp*100:.2f}%", "Trung bình khi khác người"],
            ["Thời gian xử lý toàn bộ", f"{elapsed:.2f} giây", f"~{elapsed/max(1, total_test):.3f}s / ảnh"]
        ]
        print(tabulate(summary_metrics, headers=["Chỉ số", "Giá trị", "Ghi chú"], tablefmt="grid"))
        print("=" * 70)

        # Xuất file kết quả ra JSON và CSV trong results
        csv_file = os.path.join(self.results_dir, "test_evaluation_report.csv")
        with open(csv_file, "w", encoding="utf-8-sig") as f:
            f.write("stt,file,true_person,pred_person,similarity,status,is_correct\n")
            for i, r in enumerate(records, 1):
                f.write(f'{i},"{r["file"]}","{r["true_person"]}","{r["pred_person"]}",{r["similarity"]},"{r["status"]}",{r["is_correct"]}\n')

        summary_json = os.path.join(self.results_dir, "evaluation_summary.json")
        with open(summary_json, "w", encoding="utf-8") as f:
            json.dump({
                "total_test_images": total_test,
                "correct_count": correct_count,
                "wrong_count": wrong_count,
                "no_face_count": no_face_count,
                "accuracy_percent": round(accuracy, 2),
                "threshold": threshold,
                "mean_genuine_sim": round(float(mean_gen), 4),
                "mean_impostor_sim": round(float(mean_imp), 4),
                "elapsed_seconds": round(elapsed, 2)
            }, f, ensure_ascii=False, indent=2)

        print(f"\n💾 Đã lưu báo cáo chi tiết tại:")
        print(f"  • File CSV  : {csv_file}")
        print(f"  • File JSON : {summary_json}")

        return records


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    train_dir = os.path.join(base_dir, "Camera", "Train")
    test_dir = os.path.join(base_dir, "Camera", "Test")

    if not os.path.exists(train_dir):
        alt_train = os.path.join(base_dir, "Train")
        if os.path.exists(alt_train):
            train_dir = alt_train
    if not os.path.exists(test_dir):
        alt_test = os.path.join(base_dir, "Test")
        if os.path.exists(alt_test):
            test_dir = alt_test

    service = FaceRecognitionPipeline(base_dir=base_dir, model_name="buffalo_l", det_size=(320, 320), det_thresh=0.30)

    # 1. Huấn luyện / Đăng ký từ tập Train
    service.train(train_dir=train_dir, reset=True)

    # 2. Chạy thử nghiệm nhận diện trên toàn bộ ảnh Test
    service.test(test_dir=test_dir, threshold=0.48)


if __name__ == "__main__":
    main()
