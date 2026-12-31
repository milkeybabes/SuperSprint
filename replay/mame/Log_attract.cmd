@echo off
setlocal
cd /d "%~dp0"
set "MAME=mame.exe"
if not exist "%MAME%" set "MAME=mame64.exe"
if not exist "%MAME%" goto missing
if not exist "attract.lua" goto missing
if exist "SS_attract.csv" (
 echo Please rename the existing SS_attract.csv to keep that result.
 pause
 exit /b 1
)
echo Leave the demo running without coins. Press Esc after Track 8 finishes.
"%MAME%" ssprint -autoboot_delay 0 -autoboot_script attract.lua
if errorlevel 1 goto failed
if not exist "SS_attract.csv" goto failed
echo Saved SS_attract.csv
pause
exit /b
:missing
echo Put Log_attract.cmd, and attract.lua beside mame.exe.
pause
exit /b 1
:failed
echo Attract mode or logging failed. Check the MAME messages above.
pause
exit /b 1
