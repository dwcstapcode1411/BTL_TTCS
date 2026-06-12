# Hướng dẫn chạy Dự án Nhận diện Biển số xe AI Core Vision

Dự án này sử dụng mô hình YOLO để cắt vùng biển số và thuật toán Generalized OCR (EasyOCR kết hợp 14 biến thể tiền xử lý nội tại cùng Levenshtein Voting) để đọc chuẩn xác cấu trúc biển số xe Việt Nam.

## 1. Yêu cầu hệ thống
- Môi trường: Python 3
- Đã cài đặt đầy đủ các thư viện cần thiết: `ultralytics`, `easyocr`, `opencv-python`, `numpy`, `torch`.
- (Tùy chọn) Khuyến nghị chạy bằng GPU để tốc độ đạt mức tối đa.

## 2. Kích hoạt môi trường
Nếu dự án đang nằm trong Virtual Environment (môi trường ảo), hãy bật nó lên trước khi chạy:
```powershell
.\env\Scripts\activate
```

## 3. Cú pháp chạy chương trình
Hệ thống đã được thiết kế lại tối ưu để tự động quét cả hình ảnh và video. 

### 👉 Cách 1: Chạy tự động duyệt toàn bộ thư mục `uploads/`
Nếu không truyền tham số nào, hệ thống sẽ tự động quét toàn bộ ảnh và video trong thư mục `uploads/`. Sau mỗi ảnh, nhấn phím bất kỳ để xem ảnh tiếp theo.
```powershell
python main.py
```

### 👉 Cách 2: Chạy kiểm thử tự động (Auto-Test)
Sử dụng cờ `--auto` để hệ thống duyệt qua toàn bộ thư mục `uploads/` với tốc độ cao nhất mà không dừng lại chờ phím bấm (Rất hữu ích khi cần benchmark số lượng lớn).
```powershell
python main.py --auto
```

### 👉 Cách 3: Chạy hiển thị luồng Debug chi tiết cho 1 file cụ thể
Sử dụng cờ `--file` và truyền vào đường dẫn file ảnh hoặc video. Ở chế độ này, đối với ảnh tĩnh, hệ thống sẽ bật lên cửa sổ debug hiển thị toàn bộ 14 biến thể tiền xử lý để bạn quan sát.
```powershell
python main.py --file uploads/test.jpg
```

## 4. Đặc tả hệ thống
- **Đối với Ảnh tĩnh**: Hệ thống sinh ra 14 biến thể ánh sáng, tương phản khác nhau, sau đó dùng thuật toán Levenshtein Voting gom nhóm kết quả để chọn ra chuỗi text chuẩn xác nhất chống ảo giác OCR.
- **Đối với Video**: Hệ thống sẽ ép luồng khung hình về mức 4 FPS (chống lag CPU/GPU). Mọi khung hình đều được bám đuổi (Tracking) và ghi nhận kết quả. Cuối cùng, hệ thống bỏ phiếu để chốt kết quả hoàn hảo tuyệt đối không dính nét thừa.
- **Ghi log**: Mọi kết quả cuối cùng đối với Video sẽ được ghi trực tiếp vào tệp `results.txt` để tích hợp với Database của bạn.
