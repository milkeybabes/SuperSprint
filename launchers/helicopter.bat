@echo off
cd /d "%~dp0.."
python play.py --rescue %*
if errorlevel 1 pause
