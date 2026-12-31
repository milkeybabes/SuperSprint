@echo off
cd /d "%~dp0.."
python replay.py %*
if errorlevel 1 pause
