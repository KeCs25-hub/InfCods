@echo off
chcp 65001 >nul

cd /d "%~dp0"

title SPACE CLOWNS 3D 0.2

color 0A

echo.
echo ============================================
echo          SPACE CLOWNS 3D 0.2
echo            СВЕРХУРОЧНЫЕ
echo ============================================
echo.

if not exist server.py (
    echo ОШИБКА: отсутствует server.py
    pause
    exit /b
)

if not exist index.html (
    echo ОШИБКА: отсутствует index.html
    pause
    exit /b
)

if not exist overtime.py (
    echo ОШИБКА: отсутствует overtime.py
    pause
    exit /b
)

if not exist three.min.js (
    echo ВНИМАНИЕ: отсутствует three.min.js
)

echo Проверка файлов завершена.
echo Запуск локального сервера...
echo.

start "" cmd /c "timeout /t 2 /nobreak >nul & start http://localhost:8000"

python --version >nul 2>&1

if errorlevel 1 (
    py overtime.py
) else (
    python overtime.py
)

pause