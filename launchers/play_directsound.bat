@echo off
setlocal
cd /d "%~dp0.."
set "SDL_AUDIODRIVER=directsound"
python play.py %*
if errorlevel 1 pause
