@echo off
cd /d "%~dp0.."
python play.py --players 2 %*
if errorlevel 1 pause
