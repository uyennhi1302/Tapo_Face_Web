import os
import sys
import json
import pickle
import numpy as np
import cv2
from typing import Optional, List
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, UploadFile, Query, HTTPException
from fastapi.responses import JSONResponse
import uvicorn
from pydantic import BaseModel

from insightface.app import FaceAnalysis

# ==============================================================================
# 1. CẤU HÌNH ĐƯỜNG DẪN & KHỞI TẠO PIPELINE
# ==============================================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(BASE_DIR, "models")
RESULTS_DIR = os.path.join(BASE_DIR, "results")
DB_DIR = os.path.join(RESULTS_DIR, "db_json")
TRAIN_DIR = os.path.join(BASE_DIR, "Camera", "Train")

DEFAULT_THRESHOLD = 0.48
DET_SIZE = (320, 320)
DET_THRESH = 0.30

class FaceEngine:
    def __init__(self):
        self.app = None
        self.centroids = {}
        self.person_ids = []
        self.centroid_matrix = None

    def initialize(self):
        print("[API] Đang tải mô hình InsightFace Buffalo_L...")
        self.app = FaceAnalysis(name="buffalo_l", root=MODELS_DIR, providers=["CPUExecutionProvider"])
        self.app.prepare(ctx_id=-1, det_size=DET_SIZE, det_thresh=DET_THRESH)
        self.load_database()
        print(f"[API] Khởi tạo hoàn tất! Số danh tính đã sẵn sàng: {len(self.person_ids)}")

    def load_database(self):
        centroids_path = os.path.join(DB_DIR, "db_centroids.pkl")
        if os.path.exists(centroids_path):
            with open(centroids_path, "rb") as f:
                self.centroids = pickle.load(f)
        else:
            print("[API] Chưa tìm thấy CSDL centroids, tiến hành đăng ký từ Train...")
            self.auto_train()

        self.person_ids = sorted(list(self.centroids.keys()))
        if self.person_ids:
            vectors = [self.centroids[pid] for pid in self.person_ids]
            mat = np.array(vectors, dtype=np.float32)
            norms = np.linalg.norm(mat, axis=1, keepdims=True)
            norms[norms == 0] = 1e-12
            self.centroid_matrix = mat / norms
        else:
            self.centroid_matrix = None

    def auto_train(self):
        """Học dữ liệu mẫu từ Camera/Train nếu chưa có CSDL."""
        if not os.path.exists(TRAIN_DIR):
            print(f"[API] Không tìm thấy {TRAIN_DIR}")
            return

        from recognizer import FaceRecognitionPipeline
        pipeline = FaceRecognitionPipeline(base_dir=BASE_DIR, det_size=DET_SIZE, det_thresh=DET_THRESH)
        pipeline.train(train_dir=TRAIN_DIR, reset=True)
        self.centroids = pipeline.db.centroids

    def recognize(self, img_bgr, threshold=DEFAULT_THRESHOLD):
        """Nhận diện khuôn mặt từ ảnh OpenCV BGR."""
        faces = self.app.get(img_bgr)
        if len(faces) == 0:
            return {
                "success": False,
                "person_name": "NO_FACE",
                "confidence": 0.0,
                "confidence_percent": "0.00%",
                "message": "Không tìm thấy khuôn mặt trong ảnh",
                "face_count": 0,
                "bbox": []
            }

        # Chọn khuôn mặt rõ nét và có diện tích lớn nhất
        best_face = max(faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]) * f.det_score)
        bbox = [int(v) for v in best_face.bbox]

        feat = best_face.embedding.astype(np.float32)
        feat_norm = feat / np.linalg.norm(feat)

        if self.centroid_matrix is None or len(self.person_ids) == 0:
            return {
                "success": False,
                "person_name": "UNKNOWN",
                "confidence": 0.0,
                "confidence_percent": "0.00%",
                "message": "CSDL mẫu đang trống",
                "face_count": len(faces),
                "bbox": bbox
            }

        sims = np.dot(self.centroid_matrix, feat_norm)
        best_idx = int(np.argmax(sims))
        best_sim = float(sims[best_idx])
        pred_person = self.person_ids[best_idx]

        is_valid = best_sim >= threshold

        return {
            "success": is_valid,
            "person_name": pred_person if is_valid else "UNKNOWN",
            "confidence": round(best_sim, 4),
            "confidence_percent": f"{best_sim * 100:.2f}%",
            "message": "Nhận diện thành công" if is_valid else f"Độ tương đồng ({best_sim*100:.1f}%) dưới ngưỡng an toàn ({threshold*100:.1f}%)",
            "face_count": len(faces),
            "bbox": bbox
        }


engine = FaceEngine()

# ==============================================================================
# 2. KHỞI TẠO FASTAPI APP
# ==============================================================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Khởi tạo mô hình một lần duy nhất khi API khởi động
    engine.initialize()
    yield

app = FastAPI(
    title="InsightFace Recognition Service",
    description="API nhận diện khuôn mặt độc lập sử dụng mô hình InsightFace Buffalo_L",
    version="1.0.0",
    lifespan=lifespan
)

class RecognitionResponse(BaseModel):
    success: bool
    person_name: str
    confidence: float
    confidence_percent: str
    message: str
    face_count: int
    bbox: List[int]

@app.get("/")
def root():
    return {
        "service": "InsightFace Recognition Service",
        "status": "online",
        "port": 8001,
        "registered_identities": engine.person_ids,
        "total_identities": len(engine.person_ids)
    }

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "identities_count": len(engine.person_ids)
    }

@app.post("/recognize", response_model=RecognitionResponse)
async def recognize_endpoint(
    file: UploadFile = File(..., description="Tệp ảnh cần nhận diện (JPG, PNG, BMP)"),
    threshold: Optional[float] = Query(DEFAULT_THRESHOLD, description="Ngưỡng tương đồng cosine (mặc định: 0.48)")
):
    try:
        contents = await file.read()
        if not contents:
            raise HTTPException(status_code=400, detail="Tệp ảnh rỗng")

        # Decode ảnh từ byte buffer
        nparr = np.frombuffer(contents, np.uint8)
        img_bgr = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if img_bgr is None:
            raise HTTPException(status_code=400, detail="Không thể giải mã định dạng ảnh tải lên")

        result = engine.recognize(img_bgr, threshold=threshold)
        return JSONResponse(content=result)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi xử lý nhận diện: {str(e)}")


def start_server(host="0.0.0.0", port=8001):
    print("=" * 65)
    print(f"🚀 KHỞI ĐỘNG FASTAPI FACE RECOGNITION SERVICE")
    print(f"• Địa chỉ: http://{host}:{port}")
    print(f"• Endpoint nhận diện: POST http://{host}:{port}/recognize")
    print(f"• Tài liệu Swagger API: http://{host}:{port}/docs")
    print("=" * 65)
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    start_server(host="127.0.0.1", port=8001)
