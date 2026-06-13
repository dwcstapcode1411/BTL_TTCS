import cv2
import numpy as np
from ultralytics import YOLO
import preprocessor as pre
from ocr_reader import OCRReader

class SmartParkingAPI:
    def __init__(self, yolo_path: str = 'plate_detect.pt', gpu: bool = True):
        print("[API] Đang nạp hệ thống lõi Smart Parking...")
        self.detector = YOLO(yolo_path)
        self.ocr = OCRReader(gpu=gpu)
        print("[API] Hệ thống đã sẵn sàng!")
        
    def process_burst(self, frames: list[np.ndarray], lane_type: str = "motorbike") -> str:
        """
        Nhận vào một cụm 3-5 khung hình được chụp liên tiếp.
        Chạy YOLO lấy crop ảnh biển số nét nhất từ mỗi khung hình.
        Chạy OCR trên CÁC bản crop đó (Thay vì tạo 10 biến thể cho 1 ảnh).
        """
        all_cands = []
        is_two_line = True if lane_type == "motorbike" else False
        
        for frame in frames:
            # YOLO detect
            results = self.detector(frame, verbose=False, conf=0.1, iou=0.1, agnostic_nms=True)
            for result in results:
                if len(result.boxes) == 0:
                    continue
                
                # Chỉ lấy biển số tự tin nhất trong frame này
                best_box = max(result.boxes, key=lambda b: float(b.conf[0]))
                x1, y1, x2, y2 = map(int, best_box.xyxy[0])
                
                plate_bgr = frame[y1:y2, x1:x2]
                if plate_bgr.shape[0] < 10 or plate_bgr.shape[1] < 10:
                    continue
                
                # Tiền xử lý (Chỉ lấy 3 biến thể cơ bản nhất để chạy nhanh)
                # 1. Base (Deskew + CLAHE)
                # 2. Ngưỡng hoá nhị phân (Otsu)
                # 3. Adaptive Threshold
                desk, debug_imgs = pre.preprocess_for_ocr(plate_bgr, return_debug=True)
                _, thresh = cv2.threshold(desk, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
                adapt = pre.adaptive_gauss(desk)
                
                fast_variants = [desk, thresh, adapt]
                
                # Đọc OCR
                cands = self.ocr.read_all_variants(fast_variants)
                all_cands.extend(cands)
                
        if not all_cands:
            return ""
            
        # Dùng vote_best siêu cấp để chốt kết quả từ toàn bộ cands của các khung hình
        best_plate = self.ocr.vote_best(all_cands, is_two_line=is_two_line)
        return best_plate
