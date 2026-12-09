@echo off
rem Chay toan bo kiem thu tu dong: firmware (tren may tinh), phan tich Python, dich vu dam may.
rem Khong can thiet bi.
setlocal
cd /d "%~dp0.."
set TEMP=D:\LVT_HTT_build\tmp
set TMP=%TEMP%
set PATH=%USERPROFILE%\.platformio\packages\toolchain-gccmingw32\bin;%PATH%
set PY=%CD%\analysis\python\.venv\Scripts\python.exe
set PYTHONDONTWRITEBYTECODE=1

echo === Firmware: thu vien loc, du bao, dieu khien, gop du lieu ===
pushd firmware
"%USERPROFILE%\.platformio\penv\Scripts\pio.exe" test -e native
popd

echo.
echo === Phan tich Python ===
pushd analysis\python
"%PY%" -m unittest discover -s tests
popd

echo.
echo === Dich vu dam may ===
set PYTHONPATH=%CD%\cloud\common
pushd cloud\ingest_service
"%PY%" -m unittest discover -s tests
popd
pushd cloud\forecast_service
"%PY%" -m unittest discover -s tests
popd

echo.
pause
