@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Делаю резервную копию базы valve_expo...
echo.
"..\.venv\Scripts\python.exe" backup_db.py
echo.
echo Готово. Можно закрыть это окно.
pause
