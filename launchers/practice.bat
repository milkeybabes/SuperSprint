@echo off
cd /d "%~dp0.."
python play.py --practice %*
if errorlevel 1 pause
