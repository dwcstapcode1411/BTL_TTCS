@echo off
echo ===================================================
echo   CAI DAT HE THONG SMART PARKING (MICROSERVICE)
echo ===================================================
echo.
echo 1. Tao moi truong ao (Virtual Environment) voi Python 3.12...
py -3.12 -m venv env

echo 2. Dang kich hoat moi truong ao va cai dat thu vien...
call env\Scripts\activate.bat
pip install --upgrade pip
pip install -r requirements.txt

echo.
echo ===================================================
echo   CAI DAT HOAN TAT!
echo   Vui long chay file start_system.bat de mo he thong
echo ===================================================
pause
