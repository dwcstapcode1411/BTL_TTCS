@echo off
echo ===================================================
echo   KHOI DONG HE THONG SMART PARKING
echo ===================================================
echo.
echo 1. Kich hoat moi truong ao...
call env\Scripts\activate.bat

echo 2. Khoi dong API Server (Loi AI) duoi nen...
start "Smart Parking - AI Core API" cmd /k "uvicorn api_server:app --port 8000"

echo 3. Khoi dong Giao dien Quan ly (App UI)...
echo Vui long doi API Server khoi dong hoan tat (khoang 5 giay).
timeout /t 5 /nobreak >nul
python app_ui.py

echo.
echo Da dong Giao dien. Dang tat he thong...
taskkill /FI "WindowTitle eq Smart Parking - AI Core API*" /T /F >nul 2>&1
exit
