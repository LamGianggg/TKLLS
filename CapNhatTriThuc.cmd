@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
echo ========================================================================
echo   CAP NHAT CHI MUC SEMANTIC RAG ^& KIEM THU HE THONG VERILOGDB-AI
echo ========================================================================
echo [1/2] Dang tai huan luyen chi muc Semantic RAG tu kho hardware_db.json...
py training\train_semantic_rag.py
if errorlevel 1 (
    echo [LOI] Khong the cap nhat chi muc Semantic RAG!
    pause
    exit /b 1
)
echo.
echo [2/2] Dang chay bo kiem thu hoi quy (unit tests)...
python -m unittest discover -s agent -p "test_*.py"
set "result=%errorlevel%"
echo.
if "%result%"=="0" (
    echo [HOAN TAT] He thong da cap nhat tri thuc moi va vuot qua toan bo kiem thu!
) else (
    echo [CANH BAO] Co bai kiem thu that bai - vui long kiem tra log o tren.
)
pause
exit /b %result%
