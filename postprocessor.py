"""
postprocessor.py
────────────────
Hậu xử lý kết quả OCR theo chuẩn biển số xe Việt Nam:

Cấu trúc biển số VN:
  XX [A-Z] [0-9] - YYYYY     (ô tô mới)   vd: 51F1-23456
  XX [A-Z] - YYYYY            (ô tô cũ)    vd: 30A-12345
  [dòng1: XX[A-Z][0-9]] / [dòng2: YYYYY]  (xe máy)
  Trong đó XX = mã tỉnh (11–99 theo danh sách hợp lệ)
"""

import re

# ─────────────────────────────────────────────────────────────
# BẢNG KÝ TỰ DỄ NHẦM
# ─────────────────────────────────────────────────────────────

# Vị trí CẦN là chữ số → chuyển chữ → số
TO_DIGIT: dict[str, str] = {
    'O': '0', 'D': '0', 'Q': '0', 'U': '0', 'C': '0',
    'I': '1', 'L': '1', 'J': '1',
    'Z': '2',
    'A': '4',
    'S': '5',
    'G': '6',
    'T': '7',
    'B': '8', 'P': '8',
}

# Vị trí CẦN là chữ cái → chuyển số → chữ
TO_LETTER: dict[str, str] = {
    '0': 'D',
    '1': 'I',
    '2': 'Z',
    '4': 'A',
    '5': 'S',
    '8': 'B',
    '6': 'G',
    '7': 'T',
}

# ─────────────────────────────────────────────────────────────
# MÃ TỈNH HỢP LỆ VIỆT NAM
# ─────────────────────────────────────────────────────────────

VALID_PROVINCE_CODES: set[str] = {
    '11','12','14','15','16','17','18','19',
    '20','21','22','23','24','25','26','27','28','29',
    '30','31','32','33','34','35','36','37','38','39',
    '40','41','42','43','44','45','46','47','48','49',
    '50','51','52','53','54','55','56','57','58','59',
    '60','61','62','63','64','65','66','67','68','69',
    '70','71','72','73','74','75','76','77','78','79',
    '80','81','82','83','84','85','86','88','89',
    '90','92','93','95','97','98','99',
}

# Regex biển số VN hợp lệ (sau khi bỏ dấu cách/gạch)
VN_PATTERN = re.compile(
    r'^(\d{2}[A-Z]\d{5,6}|\d{2}[A-Z]{2}\d{4,5}|\d{2}[A-Z]\d[A-Z0-9]\d{4,5}|\d{2}[A-Z]\d{4,5})$'
)

# Ký tự chữ hay nhầm thành số và ngược lại ở vị trí thứ 4 của biển 2 dòng
TWO_LINE_CHAR_TO_DIGIT = {
    'H': '1', 'T': '1', 'Z': '2', 'B': '8', 'G': '6', 'S': '5', 'D': '0', 'O': '0', 'I': '1', 'L': '1'
}


# ─────────────────────────────────────────────────────────────
# SỬA KÝ TỰ TỪNG VỊ TRÍ
# ─────────────────────────────────────────────────────────────

def _fix_positions(chars: list[str], is_two_line: bool = False) -> list[str]:
    """
    Áp dụng quy tắc vị trí chuẩn biển số VN:
      Pos 0,1  → số (mã tỉnh)
      Pos 2    → chữ (Luôn là chữ trong Seri)
      Pos đuôi → số
    """
    r = list(chars)
    # Lọc bỏ các ký tự nhiễu không phải số/chữ ở đầu (vd: VES51H -> 51H)
    while len(r) > 6 and r[0] not in TO_DIGIT and not r[0].isdigit():
        # Nếu ký tự đầu không thể biến thành số (Mã tỉnh), cắt bỏ nó!
        r.pop(0)

    # Hai chữ số đầu (mã tỉnh)
    for i in range(min(2, len(r))):
        if r[i] in TO_DIGIT:
            r[i] = TO_DIGIT[r[i]]
            
    # Ký tự đầu tiên của Seri luôn là chữ
    if len(r) > 2:
        if r[2] in TO_LETTER:
            r[2] = TO_LETTER[r[2]]
            
    # Xử lý đặc thù cho biển 2 dòng (xe máy)
    if is_two_line:
        # Nếu bị dư ký tự chữ ở seri (VD: 61FT3 -> F, T, 3 là 2 chữ 1 số)
        if len(r) > 4 and r[2].isalpha() and r[3].isalpha() and r[4].isdigit():
            # Xóa ký tự chữ đầu tiên vì thường là nhiễu (FT3 -> T3)
            r.pop(2)
            
        # Ký tự thứ 4 thường là SỐ (trừ dòng xe 50cc có seri AA, AB...)
        if len(r) > 3 and r[3].isalpha():
            if r[3] not in ['A', 'B', 'C', 'D', 'E', 'F']:
                if r[3] in TWO_LINE_CHAR_TO_DIGIT:
                    r[3] = TWO_LINE_CHAR_TO_DIGIT[r[3]]
                elif r[3] in TO_DIGIT:
                    r[3] = TO_DIGIT[r[3]]
            
    # Phần đuôi biển số luôn là các con số
    suffix_start = max(3, len(r) - 5)
    if is_two_line and len(r) >= 4 and r[3].isdigit():
        suffix_start = 4 # Nếu r[3] đã là số (chuẩn xe máy), đuôi số bắt đầu từ r[4]
        
    for i in range(suffix_start, len(r)):
        if r[i] in TO_DIGIT:
            r[i] = TO_DIGIT[r[i]]
            
    return r


def _find_best_province(s: str) -> str:
    """
    Nếu 2 ký tự đầu không phải mã tỉnh hợp lệ,
    thử sửa ký tự gần nhất trong bảng nhầm.
    """
    if len(s) < 2: return s
    if s[:2] in VALID_PROVINCE_CODES:
        return s
    # Thử sửa ký tự đầu tiên
    for rep, orig in [('0', 'D'), ('1', 'L'), ('6', 'G'), ('8', 'B'), ('5', 'S'), ('7', 'T'), ('2', 'Z'), ('4', 'A')]:
        candidate = rep + s[1:]
        if candidate[:2] in VALID_PROVINCE_CODES:
            return candidate
        candidate = s[0] + rep
        if candidate[:2] in VALID_PROVINCE_CODES:
            return candidate
    return s


def postprocess(raw: str, is_two_line: bool = False) -> str:
    """
    Nhận chuỗi OCR thô → trả về biển số đã sửa và format tự động hoàn toàn,
    không sử dụng bất kỳ từ điển hardcode nào.
    """
    text = re.sub(r'[\s\-\.\,\_]', '', raw.upper())
    
    # Lọc rác (biển số thật ít nhất 6 ký tự)
    if len(text) < 6:
        return ""

    fixed = _fix_positions(list(text), is_two_line)
    s = _find_best_province(''.join(fixed))

    # Tự động định dạng cách khoảng cho đẹp
    # Ưu tiên sử dụng Regex để trích xuất chuẩn 2 số + 1/2 ký tự seri + 4/5 số cuối từ trong chuỗi
    # Điều này giúp loại bỏ rác ở giữa (vd: 86FBT37419 -> trích xuất 86 + B1/BT + 37419 nếu regex cho phép)
    # Tuy nhiên Regex hiện tại [A-Z][A-Z0-9]? chỉ match 1-2 ký tự. Ta thêm khả năng bỏ qua ký tự thừa ở giữa.
    match = re.search(r'(\d{2})([A-Z][A-Z0-9]?).*?(\d{4,5})$', s)
    if match:
        return f"{match.group(1)}{match.group(2)} {match.group(3)}"
        
    # Fallback cho các trường hợp mờ nhòe thừa/thiếu ký tự
    if len(s) >= 7:
        return f"{s[:-5]} {s[-5:]}"
    return s


# ─────────────────────────────────────────────────────────────
# ĐÁNH GIÁ ĐỘ KHỚP PATTERN
# ─────────────────────────────────────────────────────────────

def pattern_score(text: str, is_two_line: bool = False) -> int:
    """
    Chấm điểm mức độ hợp lệ của biển số VN.
    Dùng để bỏ phiếu chọn kết quả tốt nhất.

    Điểm max ≈ 30 (khớp hoàn toàn regex + mã tỉnh hợp lệ + độ dài đúng).
    """
    c = re.sub(r'[\s\-\.]', '', text.upper())
    if len(c) < 5:
        return 0

    sc = 0
    if len(c) >= 1 and c[0].isdigit():                    sc += 3
    if len(c) >= 2 and c[1].isdigit():                    sc += 3
    if len(c) >= 3 and c[2].isalpha():                    sc += 5
    if len(c) >= 4:
        if is_two_line:
            # Biển 2 dòng thì ưu tiên r[3] là số (xe >50cc)
            if c[3].isdigit(): 
                sc += 4
            elif c[3].isalpha():
                # Nếu là xe <50cc hoặc xe máy điện (VD: AA, AB, MĐ) thì ký tự thứ 4 là chữ A, B, C, D, E, F, Đ
                if c[3] in ['A', 'B', 'C', 'D', 'E', 'F']:
                    sc += 4 # Thưởng ngang bằng với số để bảo vệ xe 50cc
                else:
                    sc -= 2 # Phạt nếu là các chữ cái vô lý ở vị trí số 4
        else:
            if c[3].isdigit() or c[3].isalpha(): sc += 2
    
    digits_after_4 = sum(1 for ch in c[4:] if ch.isdigit())
    if digits_after_4 == 4 or digits_after_4 == 5:
        sc += 10    # Thưởng tối đa cho đuôi 4 hoặc 5 số
    elif digits_after_4 < 4:
        sc += digits_after_4 * 2
    else:
        sc -= (digits_after_4 - 5) * 5 # Phạt nặng nếu dư số
        
    if 7 <= len(c) <= 9:                                   sc += 4
    if c[:2] in VALID_PROVINCE_CODES:                      sc += 5
    if VN_PATTERN.match(c):                                sc += 8

    return sc


# ─────────────────────────────────────────────────────────────
# LEVENSHTEIN DISTANCE (gom nhóm kết quả giống nhau)
# ─────────────────────────────────────────────────────────────

def levenshtein(a: str, b: str) -> int:
    """Tính khoảng cách chỉnh sửa giữa 2 chuỗi (không cần thư viện)."""
    la, lb = len(a), len(b)
    dp = list(range(lb + 1))
    for i in range(1, la + 1):
        prev, dp[0] = dp[0], i
        for j in range(1, lb + 1):
            temp = dp[j]
            dp[j] = prev if a[i-1] == b[j-1] else 1 + min(prev, dp[j], dp[j-1])
            prev = temp
    return dp[lb]
