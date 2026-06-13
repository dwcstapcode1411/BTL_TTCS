"""
ocr_reader.py
─────────────
Đọc biển số xe từ các biến thể ảnh bằng EasyOCR:
Cải tiến: Levenshtein clustering để gom các kết quả giống nhau
"""

import numpy as np
import easyocr
import cv2
from postprocessor import postprocess, pattern_score, levenshtein

VALID_CHARS = '0123456789ABCDEFGHKLMNPSTUVXYZ'

# Ngưỡng khoảng cách Levenshtein để gom nhóm (<=2 = "giống nhau")
CLUSTER_DIST = 2

class OCRReader:
    def __init__(self, gpu: bool = False):
        print("Đang nạp EasyOCR...")
        self.reader = easyocr.Reader(['en'], gpu=gpu)

    def read_one(self, img: np.ndarray) -> tuple[str, float]:
        """Đọc 1 ảnh nhị phân với EasyOCR."""
        try:
            res = self.reader.readtext(
                img,
                allowlist=VALID_CHARS,
                paragraph=False,
                min_size=10,
                contrast_ths=0.1,
                adjust_contrast=0.8
            )
        except Exception:
            return "", 0.0
        if not res:
            return "", 0.0
        text = " ".join(t for (_, t, _) in res if t.strip())
        conf = float(np.mean([c for (_, _, c) in res]))
        return text.strip(), conf

    def read_all_variants(self, variants: list) -> list[tuple[str, float]]:
        """Đọc tất cả biến thể ảnh, trả về list (raw_text, confidence)."""
        seen, results = set(), []
        for img in variants:
            text, conf = self.read_one(img)
            if text and text not in seen:
                seen.add(text)
                results.append((text, conf))
        return results

    def _cluster(self, results: list[tuple[str, float]]) -> dict:
        """Gom nhóm các kết quả text bằng Levenshtein."""
        clusters = []
        for text, conf in results:
            import re
            c_text = re.sub(r'[\s\-\.\,\_]', '', text.upper())
            if len(c_text) < 5: continue
            
            placed = False
            for cl in clusters:
                if levenshtein(c_text, cl['rep']) <= CLUSTER_DIST:
                    cl['items'].append((c_text, text, conf))
                    placed = True
                    break
            if not placed:
                clusters.append({'rep': c_text, 'items': [(c_text, text, conf)]})
        return clusters

    def vote_best(self, results: list[tuple[str, float]], is_two_line: bool = False) -> str:
        clusters = self._cluster(results)
        if not clusters: return ""
        
        best_winner = ""
        best_score = -1
        
        for cl in clusters:
            items = cl['items']
            total_conf = sum(c for _, _, c in items)
            freq = len(items)
            
            from collections import Counter
            sub_counts = Counter(x[1] for x in items)
            
            # Chọn chuỗi đại diện tốt nhất trong cluster:
            # Ưu tiên 1: Điểm pattern_score (Định dạng hợp lệ nhất)
            # Ưu tiên 2: Tần suất xuất hiện của chuỗi thô đó trong cluster
            # Ưu tiên 3: Confidence
            best_in_cl = max(items, key=lambda x: (
                pattern_score(x[1], is_two_line),
                sub_counts[x[1]],
                x[2]
            ))[1]
            
            p_score = pattern_score(best_in_cl, is_two_line)
            
            # Tính điểm tổng hợp: Đưa tần suất xuất hiện (freq) lên làm yếu tố quyết định lớn nhất
            score = (freq * 100) + (p_score * 10) + total_conf
            
            if score > best_score:
                best_score = score
                best_winner = best_in_cl
                
        return postprocess(best_winner, is_two_line)

    def detect_and_read(self, plate_bgr: np.ndarray, variants: list, wh: float, return_debug: bool = False, force_two_line: bool = None) -> tuple:
        """
        Đọc OCR từ các biến thể và Voting.
        """
        if force_two_line is not None:
            is_two_line = force_two_line
        else:
            is_two_line = wh < 2.0
            
        cands = self.read_all_variants(variants)
        best_text = self.vote_best(cands, is_two_line)
        
        return (best_text, best_text, {}) if return_debug else (best_text, best_text)
