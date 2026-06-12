@echo off
echo ===================================================
echo CHAY KIEM THU DO CHINH XAC (GPU RTX 4060)
echo ===================================================
echo Kich hoat moi truong ao...
call .\env\Scripts\activate.bat

echo Dang chay bai kiem thu...
python test_accuracy2.py

pause
