@echo off
title Sakhi Health Automation Control Tower
echo ==========================================
echo Starting Sakhi Health Automation Engine...
echo ==========================================
echo.
echo [INFO] System is in Zero-Touch Mode.
echo [INFO] Update .env to add new sites; no restart required.
echo.
py src/autonomous_scheduler.py
pause
