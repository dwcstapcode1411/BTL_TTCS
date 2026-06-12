import cv2
cv2.imshow = lambda *args: None
cv2.waitKey = lambda *args: 1

from main import LicensePlateReader
import os
import re

def clean(text):
    return re.sub(r'[\s\-\.\,\_]', '', text.upper())

ground_truth_images = {
    "1.jpg": ["61T32222"],
        "3.jpg": ["75H135792", "66P189575", "84B136217"], 
        "8.1.jpg": ["51G79984"],
        "9.2.jpg": ["60A55655"],
        "11.jpg": ["61F102330"],
        "12.jpg": ["49E164481", "86B137449"],
        "13.jpg": ["86B137449"],
        "15.jpg": ["78H104652", "47K117349"],
        "19.jpg": ["51H04073"],
        "20.jpg": ["51G68882"],
        "21.jpg": ["51F70804"],
        "22.jpg": ["51H32116"],
        "test.jpg": ["51L33333"]
}

ground_truth_videos = {
    'video1.mp4': '59V184625',
    'video3.mp4': '81B334303'
}

alpr = LicensePlateReader('plate_detect.pt', gpu=True)

print("=== KIỂM THỬ ẢNH ===", flush=True)
for fname, expected in ground_truth_images.items():
    path = f'uploads/{fname}'
    if not os.path.exists(path):
        print(f"[MISSING] {fname} not found.", flush=True)
        continue
    
    seen_texts, raw_cands = alpr.process_image(path, debug=False)
    # raw_cands is a list of lists of candidates (one list per detected plate)
    # Flatten it to print or pass properly. Actually vote_best inside process_image already did the voting.
    # We can just use the outputs of process_image!
    
    found_plates = [clean(t) for t in seen_texts]
    best_val = " ".join(found_plates)
    
    match = False
    if isinstance(expected, list):
        got_list = found_plates
        all_in = True
        for e in expected:
            clean_e = clean(e)
            if not any(clean_e in g for g in got_list):
                all_in = False
                break
        if all_in and len(expected) > 0: match = True
    else:
        got_list = found_plates
        expected_clean = clean(expected)
        for g in got_list:
            if expected_clean in g:
                match = True
                break
                
    if match:
        print(f"[PASSED] {fname} | Expected: {expected} | Got: {got_list}", flush=True)
    else:
        print(f"[FAILED] {fname} | Expected: {expected} | Got: {got_list}", flush=True)
        # print(f"RAW CANDIDATES: {raw_cands}", flush=True)

print("\n=== KIỂM THỬ VIDEO ===", flush=True)
for fname, expected in ground_truth_videos.items():
    path = f'uploads/{fname}'
    if not os.path.exists(path):
        print(f"[MISSING] {fname} not found.", flush=True)
        continue
    
    _, final_results = alpr.process_video(path, headless=True, frame_skip=1)
    got = []
    if final_results:
        for res in final_results:
            got.append(clean(res))
                
    success = clean(expected) in got
    print(f"[{'PASSED' if success else 'FAILED'}] {fname} | Expected: {expected} | Got: {got}", flush=True)
