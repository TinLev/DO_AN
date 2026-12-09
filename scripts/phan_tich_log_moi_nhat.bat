@echo off
rem Phan tich file log moi nhat: bang so lieu, hinh tong quan, so sanh mo hinh du bao.
cd /d "%~dp0.."
analysis\python\.venv\Scripts\python.exe -m aqm_forecast.nightly %*
echo.
echo Hinh nam trong analysis\python\figures, bang so lieu trong data\interim.
pause
