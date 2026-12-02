@echo off
chcp 65001 >nul
title Khởi động Hệ thống Điểm danh Tapo Face Web
echo ======================================================================
echo    KHỞI ĐỘNG HỆ THỐNG ĐIỂM DANH TAPO FACE & AI RECOGNITION SERVICE
echo ======================================================================
echo.

cd /d "%~dp0"

echo [1/2] Đang khởi động Dịch vụ Nhận diện AI InsightFace (Cổng 8001)...
start "AI Face Recognition Service (Port 8001)" cmd /k "cd /d ""%~dp0"" && ""face_recognition_service\.venv\Scripts\python.exe"" ""face_recognition_service\api.py"""

echo Chờ dịch vụ AI nạp mô hình vào bộ nhớ (khoảng 3 giây)...
timeout /t 4 /nobreak >nul

echo [2/2] Đang khởi động Hệ thống Web Điểm danh (Cổng 5059)...
start "Tapo Face Web System (Port 5059)" cmd /k "cd /d ""%~dp0"" && "".venv\Scripts\python.exe"" ""web.py"""

echo.
echo ======================================================================
echo   ✅ ĐÃ KHỞI ĐỘNG THÀNH CÔNG CẢ 2 DỊCH VỤ!
echo   • AI Service API : http://127.0.0.1:8001
echo   • Web Giao diện  : http://127.0.0.1:5059
echo.
echo   Đang tự động mở trình duyệt vào hệ thống...
echo ======================================================================
timeout /t 2 /nobreak >nul
start http://127.0.0.1:5059
