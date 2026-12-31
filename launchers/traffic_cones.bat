@echo off
cd /d "%~dp0.."
python play.py --slot 3 --hazard-stage 12 --inspect-hazards %*
if errorlevel 1 pause
