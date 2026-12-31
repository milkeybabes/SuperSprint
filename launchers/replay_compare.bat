@echo off
cd /d "%~dp0.."
python replay.py --compare %*
if errorlevel 1 pause
