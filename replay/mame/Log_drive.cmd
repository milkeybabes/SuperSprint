@echo off
setlocal
cd /d "%~dp0"
set "MAME=mame.exe"
if not exist "%MAME%" set "MAME=mame64.exe"
if not exist "%MAME%" goto missing
if not exist "race.inp" goto missing
if not exist "drive.lua" goto missing
if exist "SS_drive.csv" (
 echo Please rename the existing SS_drive.csv to keep that result.
 pause
 exit /b 1
)
"%MAME%" ssprint -input_directory . -playback race.inp -exit_after_playback -autoboot_delay 0 -autoboot_script drive.lua
if errorlevel 1 goto failed
if not exist "SS_drive.csv" goto failed
echo Saved SS_drive.csv
pause
exit /b
:missing
echo Put Log_drive.cmd, drive.lua and race.inp beside mame.exe.
pause
exit /b 1
:failed
echo Playback or logging failed. Check the MAME messages above.
pause
exit /b 1
