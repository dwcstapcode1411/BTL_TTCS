import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import cv2
from PIL import Image, ImageTk
import threading
import database as db
import requests
import io
import os
from postprocessor import levenshtein

if not os.path.exists("uploads/snapshots"):
    os.makedirs("uploads/snapshots")

class SmartParkingApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Smart Parking - Hệ Thống Bãi Gửi Xe Thông Minh (Enterprise)")
        self.root.geometry("1200x700")
        
        # Biến trạng thái
        self.video_source = "uploads/video1.mp4" # Giả lập camera
        self.cap = cv2.VideoCapture(self.video_source)
        self.current_frame = None
        self.is_processing = False
        self.lane_var = tk.StringVar(value="motorbike")
        
        # Cấu hình API Server
        self.api_url = "http://127.0.0.1:8000/api/v1/recognize"
        
        self.setup_ui()
        self.update_video()
        self.refresh_table()
        
        # Ping API để kiểm tra trạng thái
        threading.Thread(target=self.check_api_status, daemon=True).start()

    def check_api_status(self):
        try:
            self.lbl_status.config(text="Sẵn sàng gửi lệnh tới API!", fg="green")
        except:
            self.lbl_status.config(text="Không kết nối được API", fg="red")

    def setup_ui(self):
        # Config layout chia làm 2 cột
        self.root.columnconfigure(0, weight=1)
        self.root.columnconfigure(1, weight=0, minsize=380)
        self.root.rowconfigure(0, weight=1)
        
        # Frame Camera (Trái)
        self.frame_camera = tk.Frame(self.root, bg="black")
        self.frame_camera.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        self.frame_camera.grid_propagate(False)
        self.frame_camera.pack_propagate(False)
        
        self.lbl_video = tk.Label(self.frame_camera, text="Đang tải Camera...", bg="black", fg="white", font=("Arial", 14))
        self.lbl_video.pack(expand=True, fill=tk.BOTH)
        
        # Frame Điều Khiển (Phải)
        self.frame_control = tk.Frame(self.root, width=380, padx=10, pady=10)
        self.frame_control.grid(row=0, column=1, sticky="ns")
        self.frame_control.pack_propagate(False)
        
        tk.Label(self.frame_control, text="CẤU HÌNH LÀN XE", font=("Arial", 12, "bold")).pack(pady=5)
        ttk.Radiobutton(self.frame_control, text="Làn Xe Máy (Biển 2 dòng)", variable=self.lane_var, value="motorbike").pack(anchor=tk.W)
        ttk.Radiobutton(self.frame_control, text="Làn Ô tô (Biển 1 dòng)", variable=self.lane_var, value="car").pack(anchor=tk.W)
        
        tk.Frame(self.frame_control, height=2, bg="gray").pack(fill=tk.X, pady=10)
        
        btn_change_vid = tk.Button(self.frame_control, text="ĐỔI VIDEO NGUỒN", font=("Arial", 10, "bold"), bg="#FF9800", fg="white", command=self.change_video)
        btn_change_vid.pack(fill=tk.X, pady=5)
        
        tk.Label(self.frame_control, text="ĐIỀU KHIỂN (Giả lập quẹt thẻ)", font=("Arial", 12, "bold")).pack(pady=5)
        
        btn_in = tk.Button(self.frame_control, text="QUẸT THẺ VÀO", font=("Arial", 14, "bold"), bg="#4CAF50", fg="white", height=2, command=self.action_in)
        btn_in.pack(fill=tk.X, pady=5)
        
        btn_out = tk.Button(self.frame_control, text="QUẸT THẺ RA", font=("Arial", 14, "bold"), bg="#f44336", fg="white", height=2, command=self.action_out)
        btn_out.pack(fill=tk.X, pady=5)
        
        self.lbl_status = tk.Label(self.frame_control, text="Hệ thống đã SẴN SÀNG!", font=("Arial", 12, "italic"), fg="green")
        self.lbl_status.pack(pady=10)
        
        tk.Frame(self.frame_control, height=2, bg="gray").pack(fill=tk.X, pady=10)
        
        tk.Label(self.frame_control, text="XE ĐANG TRONG BÃI", font=("Arial", 12, "bold")).pack(pady=5)
        
        # Table hiển thị
        columns = ("Card ID", "Biển số")
        self.tree = ttk.Treeview(self.frame_control, columns=columns, show="headings", height=15)
        self.tree.heading("Card ID", text="Card ID")
        self.tree.heading("Biển số", text="Biển số")
        self.tree.column("Card ID", width=120)
        self.tree.column("Biển số", width=150)
        self.tree.pack(fill=tk.BOTH, expand=True)

    def update_video(self):
        ret, frame = self.cap.read()
        if not ret:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ret, frame = self.cap.read()
            
        if ret:
            self.current_frame = frame.copy()
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(frame_rgb)
            
            fw = self.frame_camera.winfo_width()
            fh = self.frame_camera.winfo_height()
            if fw > 10 and fh > 10:
                img = img.resize((fw, fh), Image.Resampling.LANCZOS)
                
            imgtk = ImageTk.PhotoImage(image=img)
            self.lbl_video.imgtk = imgtk
            self.lbl_video.configure(image=imgtk)
            
        self.root.after(30, self.update_video)

    def capture_burst(self, num_frames=3):
        frames = []
        for _ in range(num_frames):
            ret, f = self.cap.read()
            if ret: frames.append(f)
        return frames

    def change_video(self):
        file_path = filedialog.askopenfilename(title="Chọn file Video", filetypes=[("Video files", "*.mp4 *.avi *.mkv")])
        if file_path:
            self.video_source = file_path
            self.cap.release()
            self.cap = cv2.VideoCapture(self.video_source)
            self.lbl_status.config(text=f"Đã đổi video: {os.path.basename(file_path)}", fg="green")

    def save_snapshot(self, frames, card_id):
        if not frames: return ""
        img = frames[len(frames)//2]
        path = f"uploads/snapshots/{card_id}_in.jpg"
        cv2.imwrite(path, img)
        return path

    def send_burst_to_api(self, frames, lane):
        files = []
        for i, frame in enumerate(frames):
            _, buffer = cv2.imencode('.jpg', frame)
            file_bytes = io.BytesIO(buffer)
            files.append(('files', (f'frame_{i}.jpg', file_bytes, 'image/jpeg')))
            
        data = {'lane_type': lane}
        try:
            response = requests.post(self.api_url, data=data, files=files, timeout=10)
            if response.status_code == 200:
                result = response.json()
                if result.get("status") == "success":
                    return result.get("plate", "")
        except Exception as e:
            print(f"API Error: {e}")
        return ""

    def action_in(self):
        card_id = simpledialog.askstring("Quẹt thẻ VÀO", "Nhập mã Card ID (Ví dụ: CARD001):")
        if not card_id: return
        card_id = card_id.strip().upper()
        
        if db.check_anti_passback(card_id):
            messagebox.showerror("Lỗi Anti-Passback", f"Thẻ {card_id} ĐANG Ở TRONG BÃI!")
            return
            
        if self.is_processing: return
        self.is_processing = True
        self.lbl_status.config(text="Đang gửi ảnh VÀO cho AI...", fg="blue")
        
        burst_frames = self.capture_burst(3)
        lane = self.lane_var.get()
        threading.Thread(target=self._thread_in, args=(burst_frames, lane, card_id), daemon=True).start()

    def _thread_in(self, frames, lane, card_id):
        plate = self.send_burst_to_api(frames, lane)
        
        if not plate:
            # Chuyển quyền xử lý hộp thoại về Luồng chính (Main Thread)
            self.root.after(0, self._handle_in_fallback, frames, card_id)
            return
            
        if db.check_plate_in_lot(plate):
            self.root.after(0, self._update_status, f"Từ chối VÀO: Biển {plate} đang trong bãi!", "red")
            self.root.after(0, lambda: messagebox.showerror("Lỗi", f"Biển số {plate} hiện đã có trong bãi!\nPhát hiện nghi vấn dùng chung biển số hoặc thẻ bị lỗi hệ thống."))
            self.root.after(0, self.refresh_table)
            return
            
        img_path = self.save_snapshot(frames, card_id)
        db.check_in(card_id, plate, img_path, False)
        
        msg = f"Đã VÀO: {plate}"
        self.root.after(0, self._update_status, msg, "green")
        self.root.after(0, self.refresh_table)

    def _handle_in_fallback(self, frames, card_id):
        """Chạy trên Main Thread để mở hộp thoại an toàn"""
        plate = simpledialog.askstring("AI Thất bại", f"Camera mờ, AI không đọc được biển!\nVui lòng nhập biển số thủ công cho thẻ {card_id}:")
        if not plate:
            self._update_status("Đã HỦY quá trình VÀO", "orange")
            return
        
        plate = plate.strip().upper()
        
        if db.check_plate_in_lot(plate):
            self._update_status(f"Từ chối VÀO: Biển {plate} đang trong bãi!", "red")
            messagebox.showerror("Lỗi", f"Biển số {plate} hiện đã có trong bãi!\nPhát hiện nghi vấn dùng chung biển số hoặc thẻ bị lỗi hệ thống.")
            self.refresh_table()
            return
            
        img_path = self.save_snapshot(frames, card_id)
        db.check_in(card_id, plate, img_path, True)
        
        self._update_status(f"Đã VÀO: {plate} (Thủ công)", "green")
        self.refresh_table()

    def action_out(self):
        card_id = simpledialog.askstring("Quẹt thẻ RA", "Nhập mã Card ID (Ví dụ: CARD001):")
        if not card_id: return
        card_id = card_id.strip().upper()
        
        car_in = db.get_car_in_by_card(card_id)
        if not car_in:
            messagebox.showerror("Lỗi", f"Thẻ {card_id} CHƯA GHI NHẬN LƯỢT VÀO!")
            return
            
        if self.is_processing: return
        self.is_processing = True
        self.lbl_status.config(text="Đang gửi ảnh RA cho AI...", fg="blue")
        
        burst_frames = self.capture_burst(3)
        lane = self.lane_var.get()
        threading.Thread(target=self._thread_out, args=(burst_frames, lane, car_in), daemon=True).start()

    def _thread_out(self, frames, lane, car_in):
        log_id, plate_in, img_path_in, time_in = car_in
        plate_out = self.send_burst_to_api(frames, lane)
        
        img_in_cv = cv2.imread(img_path_in) if os.path.exists(img_path_in) else None
        img_out_cv = frames[len(frames)//2] if frames else None
        
        self.root.after(0, self.show_checkout_dialog, log_id, plate_in, plate_out, img_in_cv, img_out_cv)

    def show_checkout_dialog(self, log_id, plate_in, plate_out, img_in_cv, img_out_cv):
        dist = levenshtein(plate_in, plate_out) if plate_out else 999
        
        dlg = tk.Toplevel(self.root)
        dlg.title("Hệ Thống Đối Soát Ra/Vào")
        dlg.geometry("900x550")
        dlg.grab_set() 
        
        # Header Cảnh báo
        header_text = ""
        header_bg = ""
        if dist <= 1:
            header_text = f"✅ KHỚP HỢP LỆ! Sai số Levenshtein: {dist} (Tự động mở Barie sau 2s)"
            header_bg = "green"
        elif dist == 2:
            header_text = f"⚠️ CẢNH BÁO MỨC 1! Sai số Levenshtein: {dist} (Bảo vệ cần xác nhận)"
            header_bg = "orange"
        else:
            header_text = f"🛑 CẢNH BÁO ĐỎ! Sai số Levenshtein > 2 hoặc Không đọc được! (Bảo vệ đối soát bằng mắt)"
            header_bg = "red"
            
        tk.Label(dlg, text=header_text, bg=header_bg, fg="white", font=("Arial", 14, "bold")).pack(fill=tk.X, pady=10)
        
        # Frame Ảnh
        frame_img = tk.Frame(dlg)
        frame_img.pack(fill=tk.BOTH, expand=True)
        
        lbl_img_in = tk.Label(frame_img, text="Ảnh VÀO không tồn tại")
        lbl_img_in.pack(side=tk.LEFT, expand=True)
        lbl_img_out = tk.Label(frame_img, text="Ảnh RA không tồn tại")
        lbl_img_out.pack(side=tk.RIGHT, expand=True)
        
        def cv2_to_tk(cv_img):
            if cv_img is None: return None
            rgb = cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(rgb).resize((400, 300), Image.Resampling.LANCZOS)
            return ImageTk.PhotoImage(image=img)
            
        img_in_tk = cv2_to_tk(img_in_cv)
        if img_in_tk:
            lbl_img_in.imgtk = img_in_tk
            lbl_img_in.config(image=img_in_tk)
            
        img_out_tk = cv2_to_tk(img_out_cv)
        if img_out_tk:
            lbl_img_out.imgtk = img_out_tk
            lbl_img_out.config(image=img_out_tk)
            
        # Frame Biển số
        frame_txt = tk.Frame(dlg)
        frame_txt.pack(fill=tk.X, pady=10)
        tk.Label(frame_txt, text=f"Biển số VÀO: {plate_in}", font=("Arial", 16, "bold")).pack(side=tk.LEFT, padx=50)
        tk.Label(frame_txt, text=f"Biển số RA: {plate_out if plate_out else 'FAILED'}", font=("Arial", 16, "bold")).pack(side=tk.RIGHT, padx=50)

        def btn_accept(is_manual=False):
            db.check_out(log_id, plate_out if plate_out else "UNKNOWN", is_manual)
            self._update_status(f"Đã mở Barie cho xe RA!", "green")
            self.refresh_table()
            dlg.destroy()
            
        frame_btn = tk.Frame(dlg)
        frame_btn.pack(pady=20)
        
        if dist <= 1:
            dlg.after(2000, lambda: btn_accept(False))
            
        tk.Button(frame_btn, text="XÁC NHẬN CƯỠNG BỨC", bg="#2196F3", fg="white", font=("Arial", 14, "bold"), command=lambda: btn_accept(True)).pack(side=tk.LEFT, padx=10)
        tk.Button(frame_btn, text="HỦY/GIỮ XE", bg="#f44336", fg="white", font=("Arial", 14, "bold"), command=lambda: [dlg.destroy(), self._update_status("Đã giữ xe", "red")]).pack(side=tk.LEFT, padx=10)

    def _update_status(self, msg, fg):
        self.lbl_status.config(text=msg, fg=fg)
        self.is_processing = False

    def refresh_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        cars = db.get_active_cars()
        for car in cars:
            self.tree.insert("", tk.END, values=(car[0], car[1]))

if __name__ == "__main__":
    root = tk.Tk()
    app = SmartParkingApp(root)
    root.mainloop()
