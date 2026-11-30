@echo off
title SENTINEL AI Launcher
echo ==========================================================
echo            SENTINEL AI // SYSTEM LAUNCHER                 
echo ==========================================================
echo.
echo Starting Backend and Frontend services...
powershell -ExecutionPolicy Bypass -File "%~dp0start_sentinel.ps1"
pause
