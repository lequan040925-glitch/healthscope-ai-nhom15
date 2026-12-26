@echo off
chcp 65001 >nul
title HealthScope AI - Nhom 15 Healthcare (DW & BI)
cd /d "%~dp0"

echo ======================================================================
echo   HEALTHSCOPE AI - TRO LY PHAN TICH KHO DU LIEU Y TE (NHOM 15)
echo ======================================================================

where py >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    echo [*] Dang khoi dong may chu HealthScope AI tai http://127.0.0.1:8100 ...
    py -3 run.py
    goto :eof
)

where python >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    echo [*] Dang khoi dong may chu HealthScope AI tai http://127.0.0.1:8100 ...
    python run.py
    goto :eof
)

echo [!] Khong tim thay Python tren PATH. Dang mo che do du phong ngoai tuyen...
start "" "01_Demo_HealthScope.html"
