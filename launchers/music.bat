@echo off
cd /d "%~dp0.."
python play.py --music
if errorlevel 1 pause
