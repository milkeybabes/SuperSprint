@echo off
cd /d "%~dp0.."
python play.py --players 3 %*
if errorlevel 1 pause
