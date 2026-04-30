@echo off
setlocal
cd /d "%~dp0"

set "NOPAUSE=0"
if /i "%~1"=="--nopause" set "NOPAUSE=1"

echo Installing deps and PyInstaller...
python -m pip install --upgrade pip
if errorlevel 1 goto err
pip install -r requirements-build.txt
if errorlevel 1 goto err

echo.
echo Building LuwangFitness.exe (onedir bundle)...
pyinstaller --noconfirm build_exe.spec
if errorlevel 1 goto err

echo.
echo Done. Run: dist\LuwangFitness\LuwangFitness.exe
echo Data folder: dist\LuwangFitness\data\
if "%NOPAUSE%"=="0" pause
exit /b 0

:err
echo Build failed.
if "%NOPAUSE%"=="0" pause
exit /b 1
