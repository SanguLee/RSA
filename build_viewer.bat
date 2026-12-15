@echo off
setlocal
cd /d "%~dp0"
python -m pip install -r requirements.txt
python tools\generate_viewer_icon.py
if errorlevel 1 (
  echo Icon generation failed.
  exit /b 1
)
pyinstaller --noconfirm --clean --onefile --windowed --name RSAViewer --icon assets\rsa_viewer.ico --paths . viewer\app.py
if errorlevel 1 (
  echo Build failed.
  exit /b 1
)
echo.
echo Built: %cd%\dist\RSAViewer.exe
endlocal
