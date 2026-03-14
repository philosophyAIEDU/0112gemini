@echo off
chcp 65001 >nul
echo ============================================
echo   사전 초과 자동 등록 프로그램 - EXE 빌드
echo ============================================
echo.

echo [1/3] 필요한 패키지 설치 중...
pip install pyautogui keyboard pyinstaller >nul 2>&1
if errorlevel 1 (
    echo [오류] pip 설치 실패. Python이 설치되어 있는지 확인하세요.
    pause
    exit /b 1
)
echo       완료!

echo [2/3] EXE 파일 빌드 중... (1~2분 소요)
pyinstaller --noconfirm --onefile --windowed --name "사전초과자동등록" --icon=NONE overtime_macro.py
if errorlevel 1 (
    echo [오류] 빌드 실패.
    pause
    exit /b 1
)
echo       완료!

echo [3/3] 정리 중...
if exist "build" rmdir /s /q build
if exist "__pycache__" rmdir /s /q __pycache__
if exist "사전초과자동등록.spec" del "사전초과자동등록.spec"
echo       완료!

echo.
echo ============================================
echo   빌드 성공!
echo   실행 파일: dist\사전초과자동등록.exe
echo ============================================
echo.

explorer dist
pause
