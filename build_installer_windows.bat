@echo off
setlocal
cd /d "%~dp0"

echo Step 1: Building PyInstaller bundle...
call build_windows.bat --nopause
if errorlevel 1 exit /b 1

echo.
echo Step 2: Looking for Inno Setup Compiler...

set "ISCC="
if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" set "ISCC=C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if exist "C:\Program Files\Inno Setup 6\ISCC.exe" set "ISCC=C:\Program Files\Inno Setup 6\ISCC.exe"

if "%ISCC%"=="" (
    echo.
    echo Inno Setup 6 not found. Install it from: https://jrsoftware.org/isdl.php
    echo Then run this script again, or compile manually:
    echo   "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" "%~dp0installer\LuwangFitness.iss"
    pause
    exit /b 1
)

echo Using: %ISCC%
"%ISCC%" "%~dp0installer\LuwangFitness.iss"
if errorlevel 1 (
    echo Installer compile failed.
    pause
    exit /b 1
)

echo.
echo Done. Installer: installer_output\LuwangFitness_Setup.exe
explorer /select,"%CD%\installer_output\LuwangFitness_Setup.exe" 2>nul
pause
