"""
main.py
───────
Entry point – kết nối tất cả module:
  preprocessor.py  → tiền xử lý ảnh
  ocr_reader.py    → đọc biển số
  postprocessor.py → hậu xử lý (được gọi bên trong ocr_reader)

Pipeline:
  YOLO detect biển số
      ↓
  preprocessor.create_variants()  [10 biến thể ảnh]
      ↓
  ocr_reader.detect_and_read()    [1-dòng vs 2-dòng, voting]
      ↓
  postprocessor.postprocess()     [sửa ký tự theo chuẩn VN]
      ↓
  Hiển thị kết quả + pipeline
"""

import cv2
import numpy as np
from ultralytics import YOLO

import preprocessor as pre
from ocr_reader import OCRReader


class LicensePlateReader:
    def __init__(self, yolo_model_path: str = 'plate_detect.pt',
                 gpu: bool = False):
        print("Đang nạp mô hình YOLO nhận diện biển số...")
        self.detector = YOLO(yolo_model_path)

        self.ocr = OCRReader(gpu=gpu)

    def process_image(self, image_input, debug=False):
        """
        Nhận diện biển số từ ảnh. Trả về text và ảnh đã vẽ bounding box.
        Nếu debug=True, trả về thêm từ điển thông tin debug của biển số đầu tiên.
        """
        import numpy as np
        if isinstance(image_input, str):
            img = cv2.imread(image_input)
            if img is None:
                print(f"[LỖI] Không thể đọc ảnh từ {image_input}")
                return ([], None, None) if debug else ([], None)
        elif isinstance(image_input, np.ndarray):
            img = image_input.copy()
        else:
            print("[LỖI] Input không hợp lệ!")
            return ([], None, None) if debug else ([], None)

        plate_found = False
        seen_texts = set()
        seen_centers = []
        debug_info = None
        results = self.detector(img, verbose=False, conf=0.1, iou=0.1, agnostic_nms=True)

        for result in results:
            for box in result.boxes:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                
                # Bỏ qua hộp trùng lặp (YOLO NMS đôi khi lỗi) bằng cách kiểm tra tâm
                cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
                if any(abs(cx - scx) < 20 and abs(cy - scy) < 20 for scx, scy in seen_centers):
                    continue
                seen_centers.append((cx, cy))
                
                plate_bgr = img[y1:y2, x1:x2]

                wh = plate_bgr.shape[1] / max(plate_bgr.shape[0], 1)

                # ── Bước 1: Tiền xử lý ──
                variants = pre.create_variants(plate_bgr)
                if debug:
                    _, pre_debug = pre.preprocess_for_ocr(plate_bgr, return_debug=True)

                # ── Bước 2: Đọc OCR + Voting ──
                if debug:
                    plate_text, raw_text, ocr_debug = self.ocr.detect_and_read(plate_bgr, variants, wh, return_debug=True)
                else:
                    plate_text, raw_text = self.ocr.detect_and_read(plate_bgr, variants, wh)
                
                # Bỏ qua biển rác hoặc bị lặp lại do YOLO vẽ đè 2 khung hình
                if not plate_text or plate_text in seen_texts:
                    continue
                    
                if debug and debug_info is None:
                    debug_info = {"raw_text": raw_text}
                    debug_info.update(pre_debug)
                    debug_info.update(ocr_debug)
                    
                seen_texts.add(plate_text)
                plate_found = True
                
                print(f"[KET QUA] {plate_text}")

                # ── Vẽ kết quả lên ảnh gốc ──
                cv2.rectangle(img, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.putText(img, plate_text, (x1, y1 - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)

        if not plate_found:
            print("[WARN] Không phát hiện biển số nào!")

        return (list(seen_texts), img, debug_info) if debug else (list(seen_texts), img)

    def process_video(self, video_path: str, headless: bool = False, frame_skip: int = 1):
        """
        Đọc và nhận diện biển số từ video frame by frame với thuật toán Tracking.
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            print(f"[LỖI] Không thể mở video: {video_path}")
            return None, []
            
        fps = cap.get(cv2.CAP_PROP_FPS)
        if fps <= 0: fps = 30
         
        print(f"Đang xử lý video (Frame skip: {frame_skip})...")
        
        all_reads = []
        frame_count = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
                
            frame_count += 1
            if frame_count % frame_skip != 0:
                continue

            # Phiên bản cũ: Chỉ detect, không gán ID tracking
            results = self.detector.predict(frame, verbose=False, conf=0.1)
            
            if len(results[0].boxes) > 0:
                boxes = results[0].boxes.xyxy.int().cpu().tolist()
                
                for box in boxes:
                    x1, y1, x2, y2 = box
                    
                    plate_bgr = frame[y1:y2, x1:x2]
                    if plate_bgr.shape[0] == 0 or plate_bgr.shape[1] == 0:
                        continue
                        
                    variants = pre.create_variants(plate_bgr)
                    
                    # Trích xuất toàn bộ text thô từ các biến thể
                    cands = self.ocr.read_all_variants(variants)
                    all_reads.extend(cands)
                    
                    # Lấy kết quả tốt nhất tạm thời để vẽ (chỉ dùng cho hiển thị)
                    temp_best = self.ocr.vote_best(cands)
                        
                    if not headless:
                        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                        display_text = temp_best if temp_best else ""
                        cv2.putText(frame, display_text, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                    
            if not headless:
                cv2.namedWindow("Nhan dien Bien So Video", cv2.WINDOW_NORMAL)
                cv2.resizeWindow("Nhan dien Bien So Video", 1280, 720)
                cv2.imshow("Nhan dien Bien So Video", frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
                
        cap.release()
        if not headless:
            cv2.destroyAllWindows()
        
        # ── TỔNG HỢP KẾT QUẢ CHO CẢ VIDEO ──
        # Thay vì gom theo ID, chúng ta gộp toàn bộ kết quả thu được từ tất cả các khung hình và Vote 1 lần
        import os
        final_results = []
        
        if all_reads:
            best_plate = self.ocr.vote_best(all_reads)
            if best_plate:
                final_results.append(best_plate)
                
        if headless:
            return None, final_results

        with open("results.txt", "a", encoding="utf-8") as f:
            f.write(f"Video: {os.path.basename(video_path)} -> {final_results}\n")
        print(f"\n[FINAL VIDEO RESULT] {final_results}")

import sys
import argparse
import os

if __name__ == "__main__":
    print("="*60)
    print(" HỆ THỐNG NHẬN DIỆN BIỂN SỐ AI (CORE VISION)")
    print("="*60)
    print("Nhấn phím BẤT KỲ để chuyển sang file tiếp theo. Nhấn 'q' để thoát.")
    print("="*60)
    
    parser = argparse.ArgumentParser(description="Core AI Plate Recognition")
    parser.add_argument('--auto', action='store_true', help='Chạy tự động không dừng chờ phím bấm (Dành cho auto test)')
    parser.add_argument('--file', type=str, help='Đường dẫn đến 1 file ảnh hoặc video cụ thể để chạy Demo hiển thị chi tiết')
    args = parser.parse_args()

    # ====================================================================
    # ⚙️ TÙY CHỈNH CHẠY NHANH 1 FILE BẤT KỲ (ẢNH HOẶC VIDEO)
    # ====================================================================
    # Nếu bạn muốn xử lý 1 file duy nhất (để xem chi tiết hoặc test video),
    # hãy điền đường dẫn file vào biến TARGET_FILE bên dưới. 
    # Ví dụ: TARGET_FILE = "uploads/1.mp4" hoặc "uploads/13.jpg"
    # Nếu để trống (TARGET_FILE = ""), hệ thống sẽ quét HÀNG LOẠT toàn bộ thư mục.
    
    TARGET_FILE = "uploads/video1.mp4"  # <--- ĐIỀN TÊN FILE CỦA BẠN VÀO ĐÂY
    
    # ====================================================================

    if TARGET_FILE.strip():
        args.file = TARGET_FILE.strip()

    alpr = LicensePlateReader(yolo_model_path='plate_detect.pt', gpu=True)
    
    if args.file:
        file_path = args.file
        if not os.path.exists(file_path):
            print(f"[LỖI] Không tìm thấy file: {file_path}")
            sys.exit(1)
            
        print(f"\n--- Đang chạy DEMO cho: {os.path.basename(file_path)} ---")
        if file_path.lower().endswith(('.mp4', '.avi', '.mov')):
            alpr.process_video(file_path, headless=False)
        else:
            seen_texts, img_drawn, debug_info = alpr.process_image(file_path, debug=True)
            print(f"=> KẾT QUẢ OCR CUỐI CÙNG: {seen_texts}")
            if img_drawn is not None:
                # Resize ảnh gốc cho vừa
                h, w = img_drawn.shape[:2]
                if w > 1200 or h > 800:
                    scale = min(1200/w, 800/h)
                    img_drawn = cv2.resize(img_drawn, (int(w*scale), int(h*scale)))
                cv2.imshow("0. Anh goc (Kem Box)", img_drawn)
                
                # Hiển thị các bước tiền xử lý
                if debug_info:
                    print(f"=> Text thô (Raw OCR): {debug_info.get('raw_text', '')}")
                    for name, img in debug_info.items():
                        if isinstance(img, np.ndarray):
                            # Resize to make it visible
                            dh, dw = img.shape[:2]
                            cv2.imshow(name, cv2.resize(img, (dw * 2, dh * 2)))
                print("\n[INFO] Đang hiển thị các cửa sổ. Nhấn phím BẤT KỲ để thoát.")
                cv2.waitKey(0)
                cv2.destroyAllWindows()
        sys.exit(0)

    upload_dir = "uploads"
    if not os.path.exists(upload_dir):
        print(f"[LỖI] Không tìm thấy thư mục {upload_dir}. Hãy tạo thư mục và cho ảnh/video vào.")
        sys.exit(1)
        
    files = os.listdir(upload_dir)
    images = [f for f in files if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
    videos = [f for f in files if f.lower().endswith(('.mp4', '.avi', '.mov'))]
    
    print(f"\n[INFO] Đã tìm thấy {len(images)} ảnh và {len(videos)} video.\n")
    
    # Duyệt Ảnh
    for img_name in images:
        img_path = os.path.join(upload_dir, img_name)
        print(f"\n--- Đang xử lý ẢNH: {img_name} ---")
        
        seen_texts, img_drawn, debug_info = alpr.process_image(img_path, debug=True)
        if seen_texts:
            print(f"=> KẾT QUẢ CHÍNH XÁC: {', '.join(seen_texts)}")
            if debug_info:
                print(f"   (Raw OCR Text: {debug_info['raw_text']})")
        else:
            print(f"=> KHÔNG NHẬN DIỆN ĐƯỢC BIỂN SỐ!")
            
        if img_drawn is not None:
            # Resize hiển thị cho vừa màn hình
            h, w = img_drawn.shape[:2]
            if w > 1200 or h > 800:
                scale = min(1200/w, 800/h)
                img_drawn = cv2.resize(img_drawn, (int(w*scale), int(h*scale)))
            
            cv2.imshow(f"Anh: {img_name}", img_drawn)
            if debug_info and "5. Deskew" in debug_info:
                cv2.imshow(f"Tien Xu Ly: {img_name}", debug_info["5. Deskew"])
                
            wait_time = 1 if args.auto else 0
            key = cv2.waitKey(wait_time) & 0xFF
            cv2.destroyAllWindows()
            if key == ord('q'):
                print("Đã thoát theo yêu cầu.")
                sys.exit(0)

    # Duyệt Video
    for vid_name in videos:
        vid_path = os.path.join(upload_dir, vid_name)
        print(f"\n--- Đang xử lý VIDEO: {vid_name} ---")
        if not args.auto:
            print("Trình phát Video sẽ tự động chạy. Nhấn 'q' để dừng video này.")
        
        # Hàm process_video đã có sẵn vòng lặp imshow bên trong
        alpr.process_video(vid_path, headless=args.auto)
        
    print("\n[INFO] ĐÃ DUYỆT XONG TOÀN BỘ FILE TRONG THƯ MỤC UPLOADS!")