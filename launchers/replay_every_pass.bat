@echo off
cd /d "%~dp0.."
python replay.py --compare --every-pass %*
if errorlevel 1 pause
