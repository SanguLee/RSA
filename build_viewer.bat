@echo off
setlocal
cd /d "%~dp0"
python -m pip install -r requirements.txt
pyinstaller --noconfirm --clean --onefile --windowed --name RSAViewer --paths . viewer\app.py
if errorlevel 1 (
  echo Build failed.
  exit /b 1
)
echo.
echo Built: %cd%\dist\RSAViewer.exe
endlocal
