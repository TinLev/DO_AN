@echo off
rem Ghi log tu thiet bi qua dem. Nhap dup de chay; dung bang Ctrl+C.
rem Truoc khi chay: cam ESP32 vao may, dong moi cua so Serial Monitor khac.
cd /d "%~dp0.."
title Ghi log AQM - dung bang Ctrl+C
analysis\python\.venv\Scripts\python.exe scripts\capture_serial_log.py %*
echo.
pause
