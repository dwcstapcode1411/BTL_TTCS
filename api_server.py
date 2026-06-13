from typing import List
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import time
import cv2
import numpy as np
import asyncio

from smart_parking import SmartParkingAPI

# Global model instance
ai_model = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global ai_model
    print("Loading AI Models (YOLO & EasyOCR) to memory...")
    # Load model on startup
    ai_model = SmartParkingAPI(yolo_path='plate_detect.pt', gpu=True)
    print("Models loaded successfully!")
    yield
    # Cleanup on shutdown
    print("Shutting down AI Models...")
    ai_model = None

app = FastAPI(title="Smart Parking AI Core", lifespan=lifespan)

# Allow CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/api/v1/recognize")
async def recognize_plate(
    files: List[UploadFile] = File(...),
    lane_type: str = Form(default="motorbike")
):
    """
    Endpoint nhận ảnh (Burst) và trả về biển số xe
    """
    start_time = time.time()
    
    frames = []
    for file in files:
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img is not None:
            frames.append(img)
            
    if not frames:
        return {"status": "error", "message": "No valid images received", "plate": ""}

    # Chạy mô hình trong ThreadPool để không block API Server
    best_plate = await asyncio.to_thread(ai_model.process_burst, frames, lane_type)
    
    process_time = int((time.time() - start_time) * 1000)
    
    return {
        "status": "success",
        "lane_type": lane_type,
        "plate": best_plate,
        "processing_time_ms": process_time
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api_server:app", host="0.0.0.0", port=8000, reload=True)
