import sqlite3
from datetime import datetime
import os

DB_PATH = 'parking.db'

def get_db_connection():
    """Hàm trung gian mở kết nối an toàn với WAL Mode và Timeout cao"""
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.execute('PRAGMA journal_mode=WAL;')
    return conn

def init_db():
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS parking_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            card_id TEXT NOT NULL,
            plate_in TEXT,
            plate_out TEXT,
            time_in DATETIME,
            time_out DATETIME,
            img_path_in TEXT,
            status INTEGER DEFAULT 0,
            is_manual_input BOOLEAN DEFAULT 0
        )
    ''')
    # Đánh chỉ mục để tra cứu cực nhanh
    c.execute('CREATE INDEX IF NOT EXISTS idx_card_status ON parking_logs(card_id, status);')
    conn.commit()
    conn.close()

def check_anti_passback(card_id: str) -> bool:
    """Kiểm tra thẻ có đang trong bãi không. Trả về True nếu đang trong bãi."""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT id FROM parking_logs WHERE card_id = ? AND status = 1", (card_id,))
    row = c.fetchone()
    conn.close()
    return row is not None

def check_plate_in_lot(plate_text: str) -> bool:
    """Kiểm tra biển số xe có đang trong bãi không. Trả về True nếu đang trong bãi."""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT id FROM parking_logs WHERE plate_in = ? AND status = 1", (plate_text,))
    row = c.fetchone()
    conn.close()
    return row is not None

def check_in(card_id: str, plate_text: str, img_path: str, is_manual: bool = False):
    """Ghi log lượt VÀO mới"""
    conn = get_db_connection()
    c = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute('''
        INSERT INTO parking_logs (card_id, plate_in, time_in, img_path_in, status, is_manual_input)
        VALUES (?, ?, ?, ?, 1, ?)
    ''', (card_id, plate_text, now, img_path, 1 if is_manual else 0))
    conn.commit()
    conn.close()
    return True

def get_car_in_by_card(card_id: str):
    """Tìm thông tin VÀO của thẻ"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('''
        SELECT id, plate_in, img_path_in, time_in 
        FROM parking_logs 
        WHERE card_id = ? AND status = 1
    ''', (card_id,))
    row = c.fetchone()
    conn.close()
    return row

def check_out(log_id: int, plate_out: str, is_manual: bool = False):
    """Cập nhật lượt RA"""
    conn = get_db_connection()
    c = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute('''
        UPDATE parking_logs 
        SET plate_out = ?, time_out = ?, status = 0, is_manual_input = ? 
        WHERE id = ?
    ''', (plate_out, now, 1 if is_manual else 0, log_id))
    conn.commit()
    conn.close()
    return True

def get_active_cars():
    """Lấy danh sách xe đang trong bãi để hiển thị UI"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT card_id, plate_in, time_in FROM parking_logs WHERE status = 1 ORDER BY id DESC")
    cars = c.fetchall()
    conn.close()
    return cars

# Khởi tạo DB khi load module
init_db()
