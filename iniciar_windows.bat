@echo off
REM Doble clic para iniciar. Requiere Python 3 y poppler (carpeta bin en el PATH).
cd /d "%~dp0"
where pdftoppm >nul 2>nul || (echo Falta poppler: descarga "poppler for Windows" y agrega su carpeta bin al PATH. & pause & exit /b 1)
if not exist .venv python -m venv .venv
call .venv\Scripts\activate.bat
pip install -q -r requirements.txt
python app.py
pause
