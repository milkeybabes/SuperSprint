@echo off
cd /d "%~dp0.."
python play.py --gears auto %*
if errorlevel 1 pause
