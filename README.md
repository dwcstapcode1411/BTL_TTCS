# Hệ Thống Quản Lý Bãi Gửi Xe Thông Minh (Smart Parking)

Dự án Bãi gửi xe thông minh ứng dụng Trí tuệ nhân tạo (YOLOv8 + EasyOCR) được kiến trúc theo mô hình **Microservice (Client - Server)**. 

Hệ thống được thiết kế hoàn toàn để có thể đem ra triển khai thực tế với các chuẩn mực về xử lý đa luồng (Thread-safe), Database chống thắt cổ chai (SQLite WAL mode), và các logic bảo mật (Anti-passback, Phát hiện tráo biển số).

---

## 🏗️ Kiến trúc Hệ thống

Dự án được tách làm 2 module độc lập:
1. **Lõi AI (API Server):**
   - Công nghệ: `FastAPI`, `Uvicorn`, `YOLO`, `EasyOCR`.
   - Chạy trên cổng mặc định `http://127.0.0.1:8000`.
   - Nhiệm vụ: Xử lý file ảnh Burst được gửi qua API dạng Multipart Form-Data, phân tích ngữ cảnh (biển 1 dòng/2 dòng) và trả về biển số xe dưới dạng JSON.
2. **Giao diện Giám sát (UI Client):**
   - Công nghệ: `Python Tkinter`, `OpenCV`, `SQLite3`.
   - Nhiệm vụ: Kết nối Camera giả lập, Quản lý thẻ RFID (Giả lập bằng thao tác nhập), Xử lý logic Check-in, Check-out, tính toán sai lệch Levenshtein và ra lệnh đóng/mở Barie.

---

## 🚀 Hướng Dẫn Cài Đặt (Dành cho máy tính mới)

**Yêu cầu hệ thống:**
- Phải cài đặt **Python 3.12** (Khuyến nghị) hoặc Python 3.9 - 3.11.
- Nên có Card đồ họa rời (NVIDIA) để chạy AI nhanh nhất. Lõi AI đã được ép cứng tải bộ cài PyTorch CUDA 12.1 siêu tốc. Nếu không có GPU, hệ thống sẽ chạy bằng CPU (Sẽ mất 1-3 giây cho mỗi lần quét).

**Bước cài đặt:**
1. Mở thư mục dự án.
2. Nhấp đúp chuột vào file **`install.bat`**.
3. Hệ thống sẽ tự động tạo môi trường ảo (`env`) và tải về toàn bộ các thư viện AI / Web Server cần thiết. Vui lòng chờ đến khi màn hình báo **CAI DAT HOAN TAT!**.

---

## 🎮 Hướng Dẫn Khởi Chạy (Sử dụng Hàng Ngày)

Chỉ cần nhấp đúp chuột vào file **`start_system.bat`**.
Hệ thống sẽ tự động:
1. Bật Lõi AI chạy ngầm.
2. Mở Giao diện Quản lý UI lên màn hình chính.

**(Lưu ý: Nếu bạn tắt cửa sổ UI, hệ thống cũng sẽ tự động tắt lõi AI ngầm để giải phóng RAM cho máy tính).**

---

## 🛠️ Hướng Dẫn Sử Dụng Giao Diện
- **Mô phỏng Thẻ RFID:** Do hệ thống không có đầu đọc thẻ vật lý, bạn sẽ nhấp vào nút [Quẹt Thẻ Vào] hoặc [Quẹt Thẻ Ra] để kích hoạt nhập thẻ giả lập (VD: Nhập `CARD001`, `VIP02`,...).
- **Đổi Camera Nguồn:** Có thể dùng nút [ĐỔI VIDEO NGUỒN] để chọn các đoạn Video giả lập khác nhau để test AI.
- **Tài liệu API (Swagger):** Dành cho lập trình viên muốn viết Web hoặc App Mobile kết nối với lõi AI. Truy cập `http://localhost:8000/docs` sau khi hệ thống đã khởi chạy.

---

## 🚨 Các Kịch Bản Nghiệp Vụ (Use Cases) đã Tích hợp
- **Anti-Passback:** Một thẻ đã gửi xe vào bãi sẽ không thể được quét vào thêm một lần nào nữa.
- **Unique License Plate (Chống trùng lặp):** Hệ thống sẽ rà soát và CHẶN mở barie nếu nhận diện được biển số vừa quét đang tồn tại bên trong bãi (phát hiện giả mạo biển số hoặc lỗi thẻ).
- **Đối soát tự động:** Tự mở barie nếu sai lệch biển số (Vào/Ra) $\le 1$ ký tự.
- **Cảnh báo Vàng:** Cảnh báo và chờ bảo vệ duyệt nếu sai lệch $= 2$ ký tự.
- **Cảnh báo Đỏ:** Báo động và bắt bảo vệ xác nhận thủ công nếu phát hiện nghi vấn trộm xe (sai lệch $> 2$ ký tự).

---

## 🔬 Chế Độ Chạy Thử Thuật Toán (Dành Cho Giảng Viên)
Ngoài việc chạy theo chuẩn Microservice, hệ thống vẫn giữ lại bộ khung Test Thuật Toán gốc (Chạy Offline không cần FastAPI):
- **`main.py`:** File chạy YOLO + OCR trực tiếp lên video bằng OpenCV (Phù hợp để mở lên trình diễn luồng xử lý ảnh chay cho giảng viên xem).
- **`test_accuracy2.py`:** Script chấm điểm tự động mô hình AI. Nó sẽ tự động quét thư mục `test_images`, so sánh kết quả OCR với đáp án chuẩn và in ra kết quả **PASSED / FAILED** ở màn hình terminal. 
- *Cách dùng:* Kích hoạt môi trường `env\Scripts\activate` sau đó chạy `python main.py` hoặc `python test_accuracy2.py`.
