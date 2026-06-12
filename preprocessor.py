"""
preprocessor.py
───────────────
Tiền xử lý ảnh biển số:
  1. Chuẩn hoá kích thước
  2. Xử lý ánh sáng  (CLAHE nhiều mức, gamma, histogram stretch)
  3. Xử lý nhiễu    (Bilateral, Median, Gaussian)
  4. Tăng sắc nét   (Unsharp mask, Laplacian)
  5. Xoay thẳng     (Deskew qua minAreaRect)
  6. Ngưỡng hoá     (Otsu, Adaptive, Sauvola, ...)
  7. Tạo đa biến thể → đưa vào OCR
  8. Hiển thị pipeline
"""

import cv2
import numpy as np


# ─────────────────────────────────────────────────────────────
# 1. CHUẨN HOÁ KÍCH THƯỚC
# ─────────────────────────────────────────────────────────────

def upscale(plate_bgr: np.ndarray, target_h: int = 80) -> np.ndarray:
    """Resize về chiều cao cố định rồi phóng to 2× (Lanczos)."""
    h, w = plate_bgr.shape[:2]
    nw = max(int(w * target_h / max(h, 1)), 160)
    std = cv2.resize(plate_bgr, (nw, target_h), interpolation=cv2.INTER_LANCZOS4)
    return cv2.resize(std, (nw * 2, target_h * 2), interpolation=cv2.INTER_CUBIC)


# ─────────────────────────────────────────────────────────────
# 2. XỬ LÝ ÁNH SÁNG
# ─────────────────────────────────────────────────────────────

def clahe(gray: np.ndarray, clip: float = 2.5, tile: int = 8) -> np.ndarray:
    """CLAHE – cân bằng histogram cục bộ."""
    return cv2.createCLAHE(clipLimit=clip, tileGridSize=(tile, tile)).apply(gray)


def gamma_correct(gray: np.ndarray, g: float = 0.7) -> np.ndarray:
    """Gamma correction – làm sáng ảnh tối."""
    return (np.power(gray / 255.0, g) * 255).astype(np.uint8)


def histogram_stretch(gray: np.ndarray) -> np.ndarray:
    """
    Histogram stretching – kéo giãn mức sáng về [0, 255].
    Hiệu quả khi ảnh bị mất contrast do sương mù hoặc đêm.
    """
    mn, mx = gray.min(), gray.max()
    if mx == mn:
        return gray
    return ((gray.astype(np.float32) - mn) / (mx - mn) * 255).astype(np.uint8)


# ─────────────────────────────────────────────────────────────
# 3. XỬ LÝ NHIỄU
# ─────────────────────────────────────────────────────────────

def bilateral(gray: np.ndarray, d: int = 11) -> np.ndarray:
    """Bilateral filter – làm mượt nhưng giữ cạnh sắc."""
    return cv2.bilateralFilter(gray, d, 17, 17)


def median_filter(gray: np.ndarray, k: int = 3) -> np.ndarray:
    """Median filter – xoá nhiễu salt-and-pepper."""
    return cv2.medianBlur(gray, k)


def nl_means(gray: np.ndarray, h: float = 10.0) -> np.ndarray:
    """Non-Local Means - Khử nhiễu nhám mờ cực kỳ thông minh, giữ nguyên nét chữ."""
    return cv2.fastNlMeansDenoising(gray, None, h, 7, 21)


def morph_contrast(gray: np.ndarray, k_size: int = 15) -> np.ndarray:
    """Tăng tương phản đa hướng bằng Top-hat và Black-hat (loại bỏ bóng râm, vết dơ)."""
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (k_size, k_size))
    top_hat = cv2.morphologyEx(gray, cv2.MORPH_TOPHAT, k)
    black_hat = cv2.morphologyEx(gray, cv2.MORPH_BLACKHAT, k)
    return cv2.add(cv2.subtract(gray, black_hat), top_hat)

# ─────────────────────────────────────────────────────────────
# 4. TĂNG SẮC NÉT
# ─────────────────────────────────────────────────────────────

def unsharp_mask(gray: np.ndarray, sigma: float = 3.0, w: float = 1.5) -> np.ndarray:
    """Unsharp mask – làm nổi bật cạnh ký tự."""
    blur = cv2.GaussianBlur(gray, (0, 0), sigma)
    return cv2.addWeighted(gray, w, blur, -(w - 1), 0)


# ─────────────────────────────────────────────────────────────
# 5. PHÁT HIỆN GÓC NGHIÊNG & XOAY THẲNG
# ─────────────────────────────────────────────────────────────

def deskew(gray: np.ndarray) -> np.ndarray:
    """
    Phát hiện góc nghiêng qua minAreaRect rồi xoay thẳng lại.
    Chỉ xử lý góc 0.5°–30° để tránh xoay nhầm.
    """
    coords = np.column_stack(np.where(gray > 0))
    if len(coords) < 20:
        return gray
    ang = cv2.minAreaRect(coords)[-1]
    ang = -(90 + ang) if ang < -45 else -ang
    if abs(ang) < 0.5 or abs(ang) > 30:
        return gray
    h, w = gray.shape
    M = cv2.getRotationMatrix2D((w // 2, h // 2), ang, 1.0)
    return cv2.warpAffine(gray, M, (w, h),
                          flags=cv2.INTER_CUBIC,
                          borderMode=cv2.BORDER_REPLICATE)


# ─────────────────────────────────────────────────────────────
# 6. NGƯỠNG HOÁ
# ─────────────────────────────────────────────────────────────

def otsu_thresh(gray: np.ndarray) -> np.ndarray:
    """Otsu global threshold."""
    _, t = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return t


def adaptive_gauss(gray: np.ndarray, block: int = 19, c: int = 8) -> np.ndarray:
    """Adaptive Gaussian threshold."""
    return cv2.adaptiveThreshold(gray, 255,
                                 cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                 cv2.THRESH_BINARY, block, c)


def adaptive_mean(gray: np.ndarray, block: int = 15, c: int = 10) -> np.ndarray:
    """Adaptive Mean threshold."""
    return cv2.adaptiveThreshold(gray, 255,
                                 cv2.ADAPTIVE_THRESH_MEAN_C,
                                 cv2.THRESH_BINARY, block, c)


def sauvola_thresh(gray: np.ndarray, win: int = 15, k: float = 0.2) -> np.ndarray:
    """
    Sauvola – ngưỡng thích ứng tốt nhất khi nền sáng không đồng đều.
    Tính ngưỡng cục bộ = mean × (1 + k × (std/128 − 1)).
    """
    f = gray.astype(np.float64)
    m  = cv2.blur(f,     (win, win))
    m2 = cv2.blur(f * f, (win, win))
    std = np.sqrt(np.clip(m2 - m * m, 0, None))
    t   = m * (1.0 + k * (std / 128.0 - 1.0))
    return np.where(f >= t, 255, 0).astype(np.uint8)


def morph_cleanup(binary: np.ndarray, k_size: int = 2) -> np.ndarray:
    """Close lỗ nhỏ → Open xoá chấm nhiễu."""
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (k_size, k_size))
    return cv2.morphologyEx(
        cv2.morphologyEx(binary, cv2.MORPH_CLOSE, k),
        cv2.MORPH_OPEN, k)


# ─────────────────────────────────────────────────────────────
# 7. TIỀN XỬ LÝ CHÍNH
# ─────────────────────────────────────────────────────────────

def preprocess_for_ocr(plate_bgr: np.ndarray, return_debug: bool = False):
    """
    Tiền xử lý cơ bản để đưa vào OCR:
    - Resize
    - Chuyển xám
    - CLAHE (cân bằng sáng)
    - Deskew (xoay thẳng)
    - Trả về ảnh xám đã xử lý. Nếu return_debug=True, trả về thêm dictionary các bước.
    """
    up   = upscale(plate_bgr)
    gray = cv2.cvtColor(up, cv2.COLOR_BGR2GRAY)
    
    # Cân bằng sáng
    cl_std = clahe(gray, clip=2.5, tile=8)
    
    # Xoay thẳng nếu nghiêng
    desk = deskew(cl_std)
    
    if return_debug:
        debug_imgs = {
            "1. Original Crop": plate_bgr,
            "2. Upscale": up,
            "3. Grayscale": gray,
            "4. CLAHE": cl_std,
            "5. Deskew": desk
        }
        return desk, debug_imgs
        
    return desk

def create_variants(plate_bgr: np.ndarray) -> list[np.ndarray]:
    """
    Tạo nhiều biến thể tiền xử lý để tăng xác suất OCR đọc đúng.
    """
    up = upscale(plate_bgr)
    gray = cv2.cvtColor(up, cv2.COLOR_BGR2GRAY)
    cl = clahe(gray, 2.5, 8)
    desk = deskew(cl)
    
    variants = []
    
    # 1. Base CLAHE (Chuẩn nhất)
    variants.append(desk)
    
    # 2. Siêu tăng tương phản & Khử nhiễu NLMeans
    nl = nl_means(desk, h=15.0)
    sh = unsharp_mask(nl, sigma=3.0, w=2.0)
    variants.append(sh)
    
    # 3. Morphological Contrast
    mc = morph_contrast(desk, k_size=15)
    variants.append(mc)
    
    # 4. Gamma tối
    g_dark = gamma_correct(desk, 0.6)
    variants.append(g_dark)
    
    # 5. Gamma sáng
    g_bright = gamma_correct(desk, 1.5)
    variants.append(g_bright)
    
    # 6. Ngưỡng hóa nhị phân
    _, thresh = cv2.threshold(desk, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    variants.append(thresh)
    
    # 7. Adaptive Threshold
    adapt = adaptive_gauss(desk)
    variants.append(adapt)
    
    # 8. Adaptive Threshold trên ảnh đã NLMeans
    adapt_nl = adaptive_gauss(nl)
    variants.append(adapt_nl)
    
    # 9. Sauvola Binarization (chống bóng đổ)
    sauv = sauvola_thresh(desk)
    variants.append(sauv)
    
    # 10. Morph Cleanup trên Otsu
    clean = morph_cleanup(thresh)
    variants.append(clean)
    
    return variants
