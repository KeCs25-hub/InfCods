@echo off
chcp 65001 >nul

cd /d "%~dp0"

title SPACE CLOWNS 3D 0.3

color 0C

echo.
echo ============================================
echo          SPACE CLOWNS 3D 0.3
echo           ПРЕМИИ НЕ БУДЕТ
echo ============================================
echo.
echo Сложность: ПОВЫШЕННАЯ
echo.
echo Проверка файлов...
echo.

if not exist server.py (
 echo Не найден server.py
 pause
 exit /b
)

if not exist index.html (
 echo Не найден index.html
 pause
 exit /b
)

if not exist overtime.py (
 echo Не найден overtime.py
 pause
 exit /b
)

if not exist hardcore.py (
 echo Не найден hardcore.py
 pause
 exit /b
)

echo Все необходимые файлы найдены!
echo Запускаем сервер...
echo.

start "" cmd /c "timeout /t 2 /nobreak >nul & start http://localhost:8000"

python --version >nul 2>&1

if errorlevel 1 (
 py hardcore.py
) else (
 python hardcore.py
)

pause