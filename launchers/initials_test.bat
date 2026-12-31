@echo off
cd /d "%~dp0.."
python play.py --initials-test %*
if errorlevel 1 pause
