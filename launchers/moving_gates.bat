@echo off
cd /d "%~dp0.."
python play.py --slot 3 --hazard-stage 7 --inspect-gates %*
if errorlevel 1 pause
