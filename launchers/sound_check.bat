@echo off
cd /d "%~dp0.."
python tools/check_speakers.py
pause
